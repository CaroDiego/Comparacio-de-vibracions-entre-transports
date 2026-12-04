from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display

try:
    import folium
    from branca.colormap import linear
except ImportError:
    folium = None
    linear = None

BASE = Path("data")
RESULTATS = Path("resultados_finales")
RESULTATS.mkdir(exist_ok=True)
N_BINS = 100
NOMS_TRANSPORTS = {"bus": "autobús", "car": "cotxe", "ferro": "tren", "moto": "motocicleta"}

def nom_transport(transport):
    return NOMS_TRANSPORTS.get(str(transport).lower(), transport)
THRESHOLD_PEAK = 3.0  # revisar si los CSV no están en m/s²

sns.set_theme(style="whitegrid", context="notebook")
pd.set_option("display.max_columns", 50)


def normalitza_columna(c):
    return re.sub(r"\s+", " ", str(c).strip().lower())


def troba_columna(columnes, eix):
    for columna in columnes:
        nom = normalitza_columna(columna)
        if nom == eix or nom.startswith(eix + " "):
            return columna
    return None


def parseja_temps(s):
    if pd.api.types.is_numeric_dtype(s):
        numerics = pd.to_numeric(s, errors="coerce")
        return numerics - numerics.iloc[0]
    temps = pd.to_datetime(s, errors="coerce", utc=True)
    if temps.notna().mean() > 0.8:
        return (temps - temps.iloc[0]).dt.total_seconds()
    numerics = pd.to_numeric(s, errors="coerce")
    return numerics - numerics.iloc[0]


def llegeix_recorrregut(path):
    with path.open("r", encoding="utf-8-sig", errors="replace") as f:
        header = next((line for line in f if not line.startswith("#")), "")
    sep = ";" if header.count(";") > header.count(",") else ","
    raw = pd.read_csv(path, sep=sep, comment="#", decimal="," if sep == ";" else ".")
    raw.columns = [str(c).strip() for c in raw.columns]

    time_col = next((c for c in raw.columns if normalitza_columna(c) == "time"), None)
    axes = {axis: troba_columna(raw.columns, axis) for axis in ("ax", "ay", "az")}
    if time_col is None or any(value is None for value in axes.values()):
        raise ValueError(f"{path.name}: faltan time o ax/ay/az; columnas={list(raw.columns)}")

    df = pd.DataFrame({
        "t": parseja_temps(raw[time_col]),
        "ax": pd.to_numeric(raw[axes["ax"]], errors="coerce"),
        "ay": pd.to_numeric(raw[axes["ay"]], errors="coerce"),
        "az": pd.to_numeric(raw[axes["az"]], errors="coerce"),
    })
    lat_col = next((c for c in raw.columns if normalitza_columna(c) in {"latitude", "lat"}), None)
    lon_col = next((c for c in raw.columns if normalitza_columna(c) in {"longitude", "lon", "long"}), None)
    if lat_col is not None and lon_col is not None:
        df["latitude"] = pd.to_numeric(raw[lat_col], errors="coerce")
        df["longitude"] = pd.to_numeric(raw[lon_col], errors="coerce")
    speed_col = next((c for c in raw.columns if normalitza_columna(c) == "speed"), None)
    if speed_col is not None:
        df["speed"] = pd.to_numeric(raw[speed_col], errors="coerce").replace(-1, np.nan)
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["t", "ax", "ay", "az"])
    df = df[df["t"].diff().fillna(1) >= 0].reset_index(drop=True)
    df["a_mag"] = np.sqrt(df[["ax", "ay", "az"]].pow(2).sum(axis=1))
    return df


def estima_fs(t):
    dt = pd.Series(t).diff().dropna()
    dt = dt[(dt > 0) & np.isfinite(dt)]
    return float(1 / dt.median()) if len(dt) else np.nan


def rms(values):
    values = pd.Series(values).dropna()
    return float(np.sqrt(np.mean(values**2))) if len(values) else np.nan


def resume_recorrregut(transport, name, df):
    duration = float(df.t.iloc[-1] - df.t.iloc[0]) if len(df) > 1 else np.nan
    peaks = int((df.a_mag > THRESHOLD_PEAK).sum())
    result = {
        "transport": transport,
        "recorregut": name,
        "mostres": len(df),
        "durada_s": duration,
        "freq_Hz": estima_fs(df.t),
        "a_mitjana": df.a_mag.mean(),
        "a_std": df.a_mag.std(),
        "rms": rms(df.a_mag),
        "p90": df.a_mag.quantile(0.90),
        "p95": df.a_mag.quantile(0.95),
        "max": df.a_mag.max(),
        "pics_per_min": peaks / duration * 60 if duration > 0 else np.nan,
    }
    if "speed" in df:
        result["velocitat_mitjana"] = df.speed.mean()
    return result


datos, errors = {}, []
for folder in sorted(path for path in BASE.iterdir() if path.is_dir()):
    datos[folder.name] = {}
    for path in sorted(folder.glob("*.csv")):
        try:
            datos[folder.name][path.stem] = llegeix_recorrregut(path)
        except Exception as exc:
            errors.append({"transport": folder.name, "fitxer": path.name, "error": str(exc)})

inventari = pd.DataFrame([
    {"transport": transport, "recorreguts": len(files), "fitxers": ", ".join(files)}
    for transport, files in datos.items()
])
display(inventari)
if errors:
    display(pd.DataFrame(errors))

resum = pd.DataFrame([
    resume_recorrregut(transport, name, df)
    for transport, files in datos.items()
    for name, df in files.items()
])
display(resum.round(3))

metrics = ["rms", "p95", "a_std", "pics_per_min"]
comparacio = resum.groupby("transport")[metrics].agg(["count", "mean", "median", "std"]).round(3)
display(comparacio)
resum.to_csv(RESULTATS / "resumen_por_recorrido.csv", index=False)
comparacio.to_csv(RESULTATS / "resumen_por_transporte.csv")

if not resum.empty:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    sns.boxplot(data=resum, x="transport", y="rms", ax=axes[0], color="#8ecae6")
    sns.stripplot(data=resum, x="transport", y="rms", ax=axes[0], color="black", size=6)
    axes[0].set(title="RMS per recorregut", ylabel="RMS de |a| (m/s²)")
    ticks = axes[0].get_xticks()
    axes[0].set_xticks(ticks)
    axes[0].set_xticklabels([nom_transport(t.get_text()) for t in axes[0].get_xticklabels()])
    sns.boxplot(data=resum, x="transport", y="p95", ax=axes[1], color="#ffb703")
    sns.stripplot(data=resum, x="transport", y="p95", ax=axes[1], color="black", size=6)
    axes[1].set(title="Percentil 95 per recorregut", ylabel="P95 de |a| (m/s²)")
    ticks = axes[1].get_xticks()
    axes[1].set_xticks(ticks)
    axes[1].set_xticklabels([nom_transport(t.get_text()) for t in axes[1].get_xticklabels()])
    plt.tight_layout()
    plt.show()

# Distribució de la magnitud: permet veure si la diferència és general o només deguda a pics.
mostres_distribucio = []
for transport, files in datos.items():
    for df in files.values():
        if not df.empty:
            mostra = df.a_mag.sample(min(5000, len(df)), random_state=42)
            mostres_distribucio.append(pd.DataFrame({"transport": transport, "a_mag": mostra}))
if mostres_distribucio:
    distribucio = pd.concat(mostres_distribucio, ignore_index=True)
    plt.figure(figsize=(11, 5))
    distribucio["transport"] = distribucio["transport"].map(nom_transport)
    ax = sns.histplot(data=distribucio, x="a_mag", hue="transport", stat="density",
                      common_norm=False, element="step", fill=False, bins=60)
    plt.title("Distribució de la magnitud de l'acceleració")
    llegenda = ax.get_legend()
    if llegenda is not None:
        llegenda.set_title("Transport")
    plt.xlabel("|a| (m/s²)")
    plt.ylabel("Densitat")
    plt.show()


def rms_movil(df, window_s=1.0):
    fs = estima_fs(df.t)
    window = max(2, int(round(fs * window_s))) if np.isfinite(fs) else 2
    return df.a_mag.rolling(window, center=True, min_periods=max(2, window // 2)).apply(
        lambda x: np.sqrt(np.mean(x * x)), raw=True
    )


def normalitza_100(df):
    return np.interp(
        np.linspace(0, 100, N_BINS),
        np.linspace(0, 100, len(df)),
        df.a_mag.to_numpy(),
    )


valid_examples = [
    (transport, name, df)
    for transport, files in datos.items()
    for name, df in files.items()
    if not df.empty
]
if valid_examples:
    transport, name, example = valid_examples[0]
    fig, ax = plt.subplots(figsize=(13, 4))
    ax.plot(example.t, example.a_mag, lw=0.5, label="|a|")
    ax.plot(example.t, rms_movil(example), lw=1.5, label="RMS mòbil (1 s)")
    ax.set(title=f"{nom_transport(transport)} — {name}", xlabel="Temps (s)", ylabel="Acceleració (m/s²)")
    ax.legend()
    plt.show()

fig, ax = plt.subplots(figsize=(12, 6))
for transport, files in datos.items():
    for df in files.values():
        ax.plot(np.linspace(0, 100, N_BINS), normalitza_100(df), alpha=0.55, lw=1, label=nom_transport(transport))
ax.set(xlabel="Percentatge del recorregut", ylabel="|a| (m/s²)", title="Vibració normalitzada al llarg del recorregut")
handles, labels = ax.get_legend_handles_labels()
unique = {nom_transport(label): handle for label, handle in zip(labels, handles)}
ax.legend(unique.values(), unique.keys())
plt.show()

if "velocitat_mitjana" in resum:
    display(resum[["transport", "rms", "p95", "velocitat_mitjana"]].corr(numeric_only=True).round(3))
    sns.scatterplot(data=resum.assign(transport=resum["transport"].map(nom_transport)), x="velocitat_mitjana", y="rms", hue="transport", s=100)
    plt.title("Relació exploratòria entre la velocitat i el RMS")
    plt.show()

# Relació mostra a mostra entre velocitat i vibració, quan el fitxer inclou GPS.
mostres_velocitat = []
for transport, files in datos.items():
    for df in files.values():
        if "speed" in df and df["speed"].notna().any():
            sub = df[["speed", "a_mag"]].dropna().sample(min(3000, df["speed"].notna().sum()), random_state=42)
            sub = sub.rename(columns={"speed": "velocitat"})
            sub["transport"] = transport
            mostres_velocitat.append(sub)
if mostres_velocitat:
    velocitat_df = pd.concat(mostres_velocitat, ignore_index=True)
    plt.figure(figsize=(10, 5))
    sns.scatterplot(data=velocitat_df.assign(transport=velocitat_df["transport"].map(nom_transport)), x="velocitat", y="a_mag", hue="transport", alpha=.25, s=18)
    plt.title("Velocitat i vibració en les mostres disponibles")
    plt.xlabel("Velocitat registrada")
    plt.ylabel("|a| (m/s²)")
    plt.show()


def crea_mapa(transport, name, df, max_points=1800):
    """Crea un mapa Folium amb punts acolorits per vibració i velocitat al tooltip."""
    required = {"latitude", "longitude"}
    if folium is None:
        return None
    if not required.issubset(df.columns):
        return None
    geo = df.dropna(subset=["latitude", "longitude", "a_mag"]).copy()
    if geo.empty:
        return None
    geo = geo[(geo.latitude.between(-90, 90)) & (geo.longitude.between(-180, 180))]
    if geo.empty:
        return None
    if len(geo) > max_points:
        geo = geo.iloc[np.linspace(0, len(geo) - 1, max_points).astype(int)]
    centre = [geo.latitude.mean(), geo.longitude.mean()]
    # OpenStreetMap no requiere API key. Definimos la capa explícitamente.
    fmap = folium.Map(location=centre, zoom_start=13, tiles=None, control_scale=True)
    folium.TileLayer(
        tiles="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr="&copy; OpenStreetMap contributors",
        name="OpenStreetMap",
        control=True,
    ).add_to(fmap)
    scale = linear.YlOrRd_09.scale(float(geo.a_mag.min()), float(geo.a_mag.max()))
    scale.caption = "Vibració |a| (m/s²)"
    vibration_layer = folium.FeatureGroup(name="Vibració |a| (m/s²)", show=True)
    speed_layer = folium.FeatureGroup(name="Velocitat", show=False)
    speed_values = geo["speed"].dropna() if "speed" in geo else pd.Series(dtype=float)
    speed_scale = linear.Blues_09.scale(float(speed_values.min()), float(speed_values.max())) if not speed_values.empty else None
    if speed_scale is not None:
        speed_scale.caption = "Velocitat"
    for row in geo.itertuples():
        speed = getattr(row, "speed", np.nan)
        speed_text = "n/d" if pd.isna(speed) else f"{speed:.2f}"
        popup = (f"<b>{nom_transport(transport)}</b><br>Vibració: {row.a_mag:.3f} m/s²<br>"
                 f"Velocitat: {speed_text}<br>Temps: {row.t:.1f} s")
        vibration_marker = folium.CircleMarker(
            location=[row.latitude, row.longitude], radius=3, weight=0,
            fill=True, fill_opacity=.75, color=scale(row.a_mag), fill_color=scale(row.a_mag),
            popup=popup, tooltip=f"{nom_transport(transport)} | v={speed_text} | a={row.a_mag:.2f} m/s²",
        )
        vibration_marker.add_to(vibration_layer)
        if speed_scale is not None and not pd.isna(speed):
            speed_marker = folium.CircleMarker(
                location=[row.latitude, row.longitude], radius=3, weight=0,
                fill=True, fill_opacity=.75, color=speed_scale(speed), fill_color=speed_scale(speed),
                popup=popup, tooltip=f"{nom_transport(transport)} | velocitat={speed:.2f} | a={row.a_mag:.2f} m/s²",
            )
            speed_marker.add_to(speed_layer)
    vibration_layer.add_to(fmap)
    if speed_scale is not None:
        speed_layer.add_to(fmap)
    scale.add_to(fmap)
    if speed_scale is not None:
        speed_scale.add_to(fmap)
    folium.LayerControl().add_to(fmap)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", name)
    output = RESULTATS / f"mapa_{transport}_{safe_name}.html"
    fmap.save(output)
    return fmap, output


mapas = []
if folium is not None:
    for transport, files in datos.items():
        for name, df in files.items():
            mapa_result = crea_mapa(transport, name, df)
            if mapa_result is not None:
                fmap, output = mapa_result
                mapas.append(output)
                
                print(f"Mapa desat: {output}")
    print(f"Mapes Folium generats: {len(mapas)}")
else:
    print("Folium no està instal·lat; instal·la folium i branca per generar els mapes.")

print("Transports disponibles:", ", ".join(sorted(datos)) or "cap")
if not datos.get("bus"):
    print("Avís: no hi ha dades d’autobús; no es poden extreure conclusions sobre aquest transport.")
if len(resum) == 0:
    print("No hi ha recorreguts vàlids.")
elif (resum.groupby("transport").size() < 3).any():
    print("Avís: algun transport té menys de 3 recorreguts; la comparació és descriptiva.")
else:
    print("Hi ha prou recorreguts per fer una comparació descriptiva per transport.")
