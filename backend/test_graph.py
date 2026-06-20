import os

# Load .env file manually at the very start
base_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(base_dir, ".."))
env_path = os.path.join(root_dir, ".env")
if os.path.exists(env_path):
    with open(env_path, "r") as f:
        for line in f:
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ[k.strip()] = v.strip()

from graph import graph_app

# Set fallback PHOENIQS_API_KEY if not already set, to ensure simulation mode runs smoothly
os.environ.setdefault("PHOENIQS_API_KEY", "dummy_key_for_testing")

def test_workflow():
    initial_state = {
        "client_id": "schneider",
        "crm_dna": {},
        "portfolio_holdings": [],
        "active_alerts": [],
        "proposed_swaps": [],
        "generated_narratives": {},
        "call_transcript_buffer": "",
        "ui_hints": [],
        "client_verbal_response": ""
    }
    
    print("--- Running State Graph for client: 'schneider' ---")
    final_state = graph_app.invoke(initial_state)
    
    print("\n--- Execution Finished. Checking Results ---")
    print(f"Client Name: {final_state['crm_dna'].get('name', 'Unknown')}")
    print(f"Risk Mandate: {final_state['crm_dna'].get('risk_profile', 'Unknown')}")
    print(f"Holdings Count: {len(final_state['portfolio_holdings'])}")
    print(f"Active Alerts: {len(final_state['active_alerts'])}")
    for alert in final_state['active_alerts']:
        print(f"  - [{alert['severity'].upper()}] {alert['title']}: {alert['description']}")
    print(f"Proposed Swaps: {final_state['proposed_swaps']}")
    analytical = final_state['generated_narratives'].get('analytical') or ''
    inspiring = final_state['generated_narratives'].get('inspiring') or ''
    print(f"Generated Analytical Copy: {analytical[:100]}...")
    print(f"Generated Inspiring Copy: {inspiring[:100]}...")
    print(f"Client Verbal Response: {final_state['client_verbal_response']}")

if __name__ == "__main__":
    test_workflow()
