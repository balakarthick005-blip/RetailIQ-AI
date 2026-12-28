"""Read-only JDBC snapshot + validation, publication and optional AI refresh."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.request import urlopen

from dashboard.analytics import load_data, metrics

ROOT = Path(__file__).resolve().parents[1]
HOME = Path(r"C:\oracle\product\10.2.0\db_1")
STATE = ROOT / ".retailiq_state"
DATA = ROOT / "data"


def validate(stage):
    sales, stock = load_data(str(stage.resolve()))
    if sales.empty or stock.empty or stock["snapshot_date"].nunique() != 1:
        raise ValueError("Missing sales/inventory or inconsistent snapshot dates")
    latest = sales["sale_date"].max().date()
    snapshot = stock["snapshot_date"].max().date()
    print(f"Validated: {len(sales)} sales lines, {len(stock)} inventory rows, "
          f"{metrics(sales)['revenue']:,.2f} net revenue; latest sales {latest}, stock {snapshot}", flush=True)
    # Reject dates that move backward relative to last valid export.
    try:
        previous_sales, previous_stock = load_data("processed")
    except (OSError, ValueError, TypeError, KeyError):
        pass
    else:
        if latest < previous_sales["sale_date"].max().date() or snapshot < previous_stock["snapshot_date"].max().date():
            raise ValueError("Export is older than the current snapshot")
    return latest, snapshot


def publish(stage, target, backup):
    # Same-volume directory renames: a short gap is possible for concurrent readers.
    if target.exists():
        target.rename(backup)
    try:
        stage.rename(target)
    except BaseException:
        if backup.exists() and not target.exists():
            backup.rename(target)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export-only", action="store_true")
    args = parser.parse_args()
    STATE.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    lock = STATE / "refresh.lock"
    try:
        with lock.open("x") as f:
            f.write(str(os.getpid()))
    except FileExistsError:
        raise SystemExit("Refresh already active or previous run crashed. Check before removing refresh.lock.")
    stage = None
    try:
        password = sys.stdin.buffer.readline().decode("utf-8-sig").rstrip("\r\n")
        if not password:
            raise ValueError("Oracle password missing")
        stage = Path(tempfile.mkdtemp(prefix=".export-", dir=DATA))
        java = HOME / "jdk/bin/java.exe"
        javac = HOME / "jdk/bin/javac.exe"
        jar = HOME / "jdbc/lib/ojdbc14.jar"
        with tempfile.TemporaryDirectory(prefix="retailiq-java-") as build:
            subprocess.run([str(javac), "-classpath", str(jar), "-d", build,
                            str(ROOT / "database/OracleExport.java")], check=True, timeout=120)
            try:
                subprocess.run([str(java), "-classpath", os.pathsep.join([build,str(jar)]),
                                "OracleExport", str(stage)], input=(password+"\n").encode("utf-8"),
                               check=True, timeout=300)
            finally:
                del password
        latest, snapshot = validate(stage)
        # Preserve non-export files inside processed (e.g. .gitkeep).
        target = DATA / "processed"
        if target.exists():
            for item in target.iterdir():
                if item.name in {"products.csv","sales.csv","inventory.csv"}:
                    continue
                dest = stage / item.name
                if item.is_dir():
                    shutil.copytree(item,dest)
                else:
                    shutil.copy2(item,dest)
        backup_dir = STATE / "export_backups"
        backup_dir.mkdir(exist_ok=True)
        backup = backup_dir / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        publish(stage,target,backup)
        print(f"CSV snapshot published. Previous snapshot (if any): {backup}",flush=True)
        if args.export_only:
            return
        yesterday = datetime.now(ZoneInfo("Asia/Kolkata")).date() - timedelta(days=1)
        if min(latest,snapshot) < yesterday:
            raise RuntimeError("Snapshot is stale. CSVs saved; AI generation and email must wait for fresh store data.")
        subprocess.run([sys.executable,"-m","ai_agents.run_crew"],cwd=ROOT,
                       stdin=subprocess.DEVNULL,check=True,timeout=900)
        with urlopen("http://127.0.0.1:8001/report-with-ai",timeout=60) as response:
            report=json.load(response)
        if report.get("ai_status")!="ready" or report.get("data_stale"):
            raise RuntimeError("Fresh matching AI report not available; do not dispatch.")
        print("Refresh complete: matching AI report ready.",flush=True)
    finally:
        if stage is not None and stage.exists():
            shutil.rmtree(stage,ignore_errors=True)
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
