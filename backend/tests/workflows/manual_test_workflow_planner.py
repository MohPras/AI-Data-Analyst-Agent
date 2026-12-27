"""Manual local Gemini planner check; this script never executes a workflow."""

from app.workflows.planner import plan_workflow


if __name__ == "__main__":
    filename = input("Dataset filename (contoh sales.csv): ").strip()
    instruction = input("Instruksi workflow: ").strip()
    result = plan_workflow(instruction, filename)
    print(result.model_dump_json(indent=2))
