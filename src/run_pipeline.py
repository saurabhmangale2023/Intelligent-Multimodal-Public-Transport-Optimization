"""
Dubai Bus Route - Master Pipeline Runner
Executes all pipeline stages in sequence.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main():
    start = time.time()

    print("=" * 60)
    print("  DUBAI BUS ROUTE OPTIMIZATION PLATFORM")
    print("  Full Pipeline Execution")
    print("=" * 60)

    # Stage 1: Data Pipeline
    print("\n" + "-" * 60)
    print("  STAGE 1: Data Ingestion & Feature Engineering")
    print("-" * 60)
    from src.data_pipeline import run_pipeline as run_data
    run_data()

    # Stage 2: Model Pipeline
    print("\n" + "-" * 60)
    print("  STAGE 2: ML Model Training & Evaluation")
    print("-" * 60)
    from src.model_pipeline import run_pipeline as run_model
    run_model()

    # Stage 3: Geospatial Pipeline
    print("\n" + "-" * 60)
    print("  STAGE 3: Geospatial Route Mapping")
    print("-" * 60)
    from src.geospatial_pipeline import run_pipeline as run_geo
    run_geo()

    # Stage 4: Optimization Pipeline
    print("\n" + "-" * 60)
    print("  STAGE 4: Fleet Optimization & Scenarios")
    print("-" * 60)
    from src.optimization_pipeline import run_pipeline as run_opt
    run_opt()

    elapsed = time.time() - start
    print("\n" + "=" * 60)
    print(f"  ALL STAGES COMPLETE -- {elapsed:.1f}s total")
    print("=" * 60)


if __name__ == "__main__":
    main()
