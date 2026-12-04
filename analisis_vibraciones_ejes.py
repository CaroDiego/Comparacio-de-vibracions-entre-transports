"""Comparación exploratoria de aceleración vibratoria por ejes.

Lee data/<transporte>/*.csv con columnas de aceleración lineal ax, ay y az.
Divide grabaciones discontinuas en tramos, aplica el mismo filtro 0.5–30 Hz
y genera métricas por fichero y resúmenes por transporte. Los ejes se
conservan como ejes del teléfono salvo que VEHICLE_AXIS_MAP se configure con
una orientación conocida y común.
"""

from __future__ import annotations

import csv
import datetime as dt
import math
import statistics
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
RESULTS_DIR = PROJECT_DIR / "resultados_finales"

HIGH_PASS_HZ = 0.5
LOW_PASS_HZ = 30.0
GAP_FACTOR = 5.0
MIN_GAP_SECONDS = 0.05
MIN_SEGMENT_SECONDS = 5.0
FILTER_SETTLE_SECONDS = 1.0
HIGH_COVERAGE_PCT = 80.0
MIN_COMPARABLE_SECONDS = 30.0

# Keep None unless phone orientation is documented and consistent for every
# included file. Example for the placement previously described in the car:
# {"vertical": "az", "longitudinal": "ay", "lateral": "ax"}
VEHICLE_AXIS_MAP: Optional[Dict[str, str]] = None

AXES = ("ax", "ay", "az")
METRICS = ("rms_ax", "rms_ay", "rms_az", "rms_3d")


def _number(value: str) -> float:
    value = str(value).strip()
    if not value:
        return math.nan
    # Some semicolon-delimited exports use decimal commas.
    return float(value.replace(",", "."))


def _time_seconds(value: str) -> float:
    value = str(value).strip()
    if "T" in value:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    return _number(value)


def _find_column(columns: Sequence[str], axis: str) -> Optional[str]:
    for column in columns:
        name = column.strip().lower()
        if name == axis or name.startswith(axis + " "):
            return column
    return None


def _read_csv(path: Path) -> Tuple[List[Tuple[float, Tuple[float, float, float]]], Optional[str]]:
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        lines = [line for line in handle if line.strip()]
    body = [line for line in lines if not line.startswith("#")]
    if not body:
        return [], "no conté files de dades"

    header = body[0].strip()
    delimiter = ";" if header.count(";") > header.count(",") else ","
    records = csv.DictReader(body, delimiter=delimiter)
    columns = records.fieldnames or []
    time_column = next((c for c in columns if c.strip().lower() == "time"), None)
    axis_columns = {axis: _find_column(columns, axis) for axis in AXES}
    if time_column is None or any(value is None for value in axis_columns.values()):
        return [], "falten time o ax/ay/az (no es barreja força G amb acceleració lineal)"

    rows = []
    for record in records:
        try:
            timestamp = _time_seconds(record[time_column])
            vector = tuple(_number(record[axis_columns[axis]]) for axis in AXES)
        except (TypeError, ValueError, KeyError):
            continue
        if math.isfinite(timestamp) and all(math.isfinite(value) for value in vector):
            rows.append((timestamp, vector))
    if len(rows) < 3:
        return [], "menys de tres mostres vàlides"
    return rows, None


def _split_segments(rows: Sequence[Tuple[float, Tuple[float, float, float]]]):
    positive_dts = [
        rows[i][0] - rows[i - 1][0]
        for i in range(1, len(rows))
        if 0 < rows[i][0] - rows[i - 1][0] < 5.0
    ]
    if not positive_dts:
        return [], math.nan, 0, math.nan
    median_dt = statistics.median(positive_dts)
    sample_rate = 1.0 / median_dt
    gap_limit = max(MIN_GAP_SECONDS, GAP_FACTOR * median_dt)
    segments = []
    current = [rows[0]]
    gap_count = 0
    max_gap = 0.0
    for row in rows[1:]:
        delta = row[0] - current[-1][0]
        if 0 < delta <= gap_limit:
            current.append(row)
        else:
            if delta > gap_limit:
                gap_count += 1
                max_gap = max(max_gap, delta)
            if len(current) > 1:
                segments.append(current)
            current = [row]
    if len(current) > 1:
        segments.append(current)
    return segments, sample_rate, gap_count, max_gap


def _filtered_values(segment):
    """One-pole high-pass then low-pass; returns settled band-pass samples."""
    previous_x = list(segment[0][1])
    high_state = [0.0, 0.0, 0.0]
    low_state = [0.0, 0.0, 0.0]
    settled = []
    start = segment[0][0]
    for index in range(1, len(segment)):
        timestamp, vector = segment[index]
        delta = timestamp - segment[index - 1][0]
        if delta <= 0:
            continue
        alpha = math.exp(-2.0 * math.pi * HIGH_PASS_HZ * delta)
        beta = math.exp(-2.0 * math.pi * LOW_PASS_HZ * delta)
        for axis_index in range(3):
            high_state[axis_index] = alpha * (
                high_state[axis_index] + vector[axis_index] - previous_x[axis_index]
            )
            low_state[axis_index] = (
                beta * low_state[axis_index]
                + (1.0 - beta) * high_state[axis_index]
            )
        previous_x = list(vector)
        if timestamp - start >= FILTER_SETTLE_SECONDS:
            settled.append(tuple(low_state))
    return settled


def _percentile(values: Sequence[float], percentile: float) -> float:
    if not values:
        return math.nan
    ordered = sorted(abs(value) for value in values)
    position = (len(ordered) - 1) * percentile
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    fraction = position - low
    return ordered[low] * (1.0 - fraction) + ordered[high] * fraction


def analyze_file(path: Path) -> Tuple[Optional[dict], Optional[str]]:
    rows, error = _read_csv(path)
    if error:
        return None, error
    segments, sample_rate, gap_count, max_gap = _split_segments(rows)
    if not segments or sample_rate <= 2.0 * LOW_PASS_HZ:
        return None, "no hi ha segments analitzables o fs no supera 2 × 30 Hz"

    full_span = rows[-1][0] - rows[0][0]
    continuous_seconds = sum(segment[-1][0] - segment[0][0] for segment in segments)
    filtered = []
    analyzed_seconds = 0.0
    for segment in segments:
        duration = segment[-1][0] - segment[0][0]
        if duration < MIN_SEGMENT_SECONDS:
            continue
        values = _filtered_values(segment)
        if len(values) < 3:
            continue
        filtered.extend(values)
        analyzed_seconds += max(0.0, duration - FILTER_SETTLE_SECONDS)
    if not filtered:
        return None, "cap tram continu no arriba als cinc segons"

    by_axis = [[sample[i] for sample in filtered] for i in range(3)]
    vector_magnitude = [math.sqrt(sum(sample[i] ** 2 for i in range(3))) for sample in filtered]
    result = {
        "transport": path.parent.name,
        "file": path.stem,
        "samples_total": len(rows),
        "duration_wall_s": full_span,
        "duration_continuous_s": continuous_seconds,
        "duration_analyzed_s": analyzed_seconds,
        "coverage_pct": 100.0 * continuous_seconds / full_span if full_span > 0 else math.nan,
        "sample_rate_median_hz": sample_rate,
        "gap_count": gap_count,
        "largest_gap_s": max_gap,
        "filter_band_hz": f"{HIGH_PASS_HZ:g}-{LOW_PASS_HZ:g}",
        "rms_ax": math.sqrt(statistics.mean(value * value for value in by_axis[0])),
        "rms_ay": math.sqrt(statistics.mean(value * value for value in by_axis[1])),
        "rms_az": math.sqrt(statistics.mean(value * value for value in by_axis[2])),
        "rms_3d": math.sqrt(statistics.mean(value * value for value in vector_magnitude)),
        "p95_abs_ax": _percentile(by_axis[0], 0.95),
        "p95_abs_ay": _percentile(by_axis[1], 0.95),
        "p95_abs_az": _percentile(by_axis[2], 0.95),
        "p95_3d": _percentile(vector_magnitude, 0.95),
        "coverage_class": "alta" if continuous_seconds > 0 and result_coverage(continuous_seconds, full_span) >= HIGH_COVERAGE_PCT else "parcial",
    }
    if VEHICLE_AXIS_MAP:
        for label, axis in VEHICLE_AXIS_MAP.items():
            if axis in AXES:
                result[f"rms_{label}"] = result[f"rms_{axis}"]
                result[f"p95_abs_{label}"] = result[f"p95_abs_{axis}"]
    return result, None


def result_coverage(continuous_seconds: float, full_span: float) -> float:
    return 100.0 * continuous_seconds / full_span if full_span > 0 else 0.0


def analyze_dataset(data_dir: Path = DATA_DIR):
    results = []
    skipped = []
    for folder in sorted(path for path in data_dir.iterdir() if path.is_dir()):
        for path in sorted(folder.glob("*.csv")):
            result, reason = analyze_file(path)
            if result is None:
                skipped.append({"transport": folder.name, "file": path.name, "reason": reason})
            else:
                results.append(result)
    return results, skipped


def summarize_by_transport(results: Sequence[dict]):
    summary = []
    transports = sorted({row["transport"] for row in results})
    for transport in transports:
        all_runs = [row for row in results if row["transport"] == transport]
        good_runs = [
            row for row in all_runs
            if row["coverage_class"] == "alta"
            and row["duration_analyzed_s"] >= MIN_COMPARABLE_SECONDS
        ]
        item = {
            "transport": transport,
            "runs_with_data": len(all_runs),
            "runs_high_coverage": len(good_runs),
            "runs_partial": len(all_runs) - len(good_runs),
        }
        for metric in METRICS:
            item[f"median_{metric}_high_coverage"] = (
                statistics.median(row[metric] for row in good_runs) if good_runs else math.nan
            )
        summary.append(item)
    return summary


def write_outputs(results: Sequence[dict], skipped: Sequence[dict], results_dir: Path = RESULTS_DIR):
    results_dir.mkdir(parents=True, exist_ok=True)
    per_file = results_dir / "vibraciones_filtradas_por_recorrido.csv"
    by_transport = results_dir / "vibraciones_filtradas_por_transporte.csv"
    skipped_file = results_dir / "vibraciones_archivos_no_incluidos.csv"
    _write_csv(per_file, results)
    _write_csv(by_transport, summarize_by_transport(results))
    _write_csv(skipped_file, skipped)
    return per_file, by_transport, skipped_file


def _write_csv(path: Path, rows: Sequence[dict]):
    if not rows:
        path.write_text("", encoding="utf-8-sig")
        return
    columns = list(rows[0])
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    results, skipped = analyze_dataset()
    paths = write_outputs(results, skipped)
    print(f"Recorreguts analitzats: {len(results)}")
    print(f"Fitxers no inclosos: {len(skipped)}")
    for path in paths:
        print(f"Desat: {path}")
    if skipped:
        print("\nFitxers no inclosos:")
        for item in skipped:
            print(f"- {item['transport']}/{item['file']}: {item['reason']}")


if __name__ == "__main__":
    main()
