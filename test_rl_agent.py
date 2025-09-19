#!/usr/bin/env python3
"""
Test script for RL Agent functionality
"""

from rl_agent import get_rl_decision
import json

def test_rl_agent():
    """Test the RL agent with sample scenario data"""
    print("🤖 Testing RL Agent Functionality")
    print("=" * 40)
    
    # Sample scenario data matching the structure from scenario file
    sample_scenario = {
        "scenario_name": "test_scenario",
        "trains": [
            {
                "id": "TR1",
                "type": "goods",
                "priority": "1-star",
                "priority_value": 1,
                "location": {"track": "T1_AB", "position": 0},
                "destination": "D",
                "state": "waiting"
            },
            {
                "id": "TR2",
                "type": "passenger", 
                "priority": "2-star",
                "priority_value": 2,
                "location": {"track": "T2_AB", "position": 0},
                "destination": "E", 
                "state": "waiting"
            },
            {
                "id": "TR3",
                "type": "express",
                "priority": "3-star",
                "priority_value": 3,
                "location": {"track": "T3_AB", "position": 5},
                "destination": "F",
                "state": "moving"
            }
        ],
        "signals": [
            {"id": "S1_A", "track": "T1_AB", "position": 20, "state": "RED", "type": "entry_signal"},
            {"id": "S2_B", "track": "T2_AB", "position": 20, "state": "RED", "type": "entry_signal"},
            {"id": "S3_C", "track": "T3_AB", "position": 20, "state": "GREEN", "type": "entry_signal"},
            {"id": "S7_F", "track": "T7_AB", "position": 5, "state": "GREEN", "type": "exit_signal"}
        ],
        "bottlenecks": [
            {
                "id": "B1",
                "location": "J1", 
                "type": "junction_capacity",
                "max_throughput": 3,
                "current_load": 1
            }
        ]
    }
    
    print("📊 Test Scenario:")
    print(f"  Trains: {len(sample_scenario['trains'])}")
    print(f"  Signals: {len(sample_scenario['signals'])}")
    print(f"  Bottlenecks: {len(sample_scenario['bottlenecks'])}")
    
    try:
        print("\n🧠 Requesting RL Decision...")
        decision = get_rl_decision(sample_scenario)
        
        if decision:
            print("✅ RL Agent Response:")
            print(f"  Success: {decision.get('success', 'N/A')}")
            print(f"  Actions: {len(decision.get('actions', []))}")
            print(f"  Confidence: {decision.get('confidence', 0):.1f}%")
            print(f"  Reasoning: {decision.get('reasoning', 'No reasoning')}")
            
            # Display actions if any
            actions = decision.get('actions', [])
            if actions:
                print("\n📋 Planned Actions:")
                for i, action in enumerate(actions, 1):
                    print(f"  {i}. Type: {action.get('type', 'unknown')}")
                    if action.get('signal_id'):
                        print(f"     Signal: {action.get('signal_id')} -> {action.get('state')}")
                    if action.get('train_id'):
                        print(f"     Train: {action.get('train_id')}")
            else:
                print("\n📋 No actions planned")
            
            print(f"\n🕒 Decision made at: {decision.get('timestamp', 'N/A')}")
            print("✅ RL Agent test completed successfully!")
            return True
            
        else:
            print("❌ RL Agent returned no decision")
            return False
            
    except Exception as e:
        print(f"❌ RL Agent test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_multiple_scenarios():
    """Test RL agent with multiple scenarios"""
    print("\n🔄 Testing Multiple Scenarios")
    print("=" * 40)
    
    scenarios = [
        {
            "name": "All trains waiting",
            "trains": [
                {"id": "TR1", "priority_value": 1, "state": "waiting", "location": {"track": "T1_AB"}},
                {"id": "TR2", "priority_value": 2, "state": "waiting", "location": {"track": "T2_AB"}},
                {"id": "TR3", "priority_value": 3, "state": "waiting", "location": {"track": "T3_AB"}}
            ],
            "signals": [
                {"id": "S1", "state": "RED"},
                {"id": "S2", "state": "RED"}, 
                {"id": "S3", "state": "RED"}
            ],
            "bottlenecks": []
        },
        {
            "name": "Mixed train states",
            "trains": [
                {"id": "TR1", "priority_value": 1, "state": "moving", "location": {"track": "T1_AB"}},
                {"id": "TR2", "priority_value": 2, "state": "waiting", "location": {"track": "T2_AB"}},
                {"id": "TR3", "priority_value": 3, "state": "arrived", "location": {"track": "T3_AB"}}
            ],
            "signals": [
                {"id": "S1", "state": "GREEN"},
                {"id": "S2", "state": "RED"},
                {"id": "S3", "state": "GREEN"}
            ],
            "bottlenecks": [
                {"id": "B1", "current_load": 2, "max_throughput": 1}
            ]
        }
    ]
    
    success_count = 0
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n🧪 Scenario {i}: {scenario['name']}")
        try:
            decision = get_rl_decision(scenario)
            if decision and decision.get('success'):
                success_count += 1
                print(f"  ✅ Decision: {len(decision.get('actions', []))} actions, {decision.get('confidence', 0):.1f}% confidence")
            else:
                print(f"  ❌ Failed or no decision")
        except Exception as e:
            print(f"  ❌ Error: {e}")
    
    print(f"\n📊 Results: {success_count}/{len(scenarios)} scenarios succeeded")
    return success_count == len(scenarios)

if __name__ == "__main__":
    print("🤖 RL Agent Testing Suite")
    print("=" * 50)
    
    test1_success = test_rl_agent()
    test2_success = test_multiple_scenarios()
    
    print("\n" + "=" * 50)
    if test1_success and test2_success:
        print("🎉 ALL TESTS PASSED! RL Agent is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the RL agent implementation.")