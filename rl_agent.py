#!/usr/bin/env python3
"""
Railway Traffic RL Agent
Reinforcement Learning agent for optimizing train traffic flow
"""

import random
import json
from typing import Dict, List, Tuple, Optional
from datetime import datetime

class RailwayRLAgent:
    """
    Reinforcement Learning Agent for Railway Traffic Control
    """
    
    def __init__(self):
        self.q_table = {}  # Simple Q-table for demonstration
        self.learning_rate = 0.1
        self.discount_factor = 0.95
        self.epsilon = 0.1  # Exploration rate
        self.action_history = []
        
    def get_state_representation(self, scenario_data: Dict) -> str:
        """
        Convert scenario data to state representation for RL
        """
        if not scenario_data:
            return "empty_state"
            
        # Extract key features for state representation
        trains = scenario_data.get('trains', [])
        signals = scenario_data.get('signals', [])
        bottlenecks = scenario_data.get('bottlenecks', [])
        
        # Create state string based on:
        # - Number of trains per priority level
        # - Current signal states
        # - Bottleneck congestion levels
        
        priority_counts = {'1': 0, '2': 0, '3': 0}
        for train in trains:
            priority = str(train.get('priority_value', 1))
            priority_counts[priority] = priority_counts.get(priority, 0) + 1
            
        signal_states = []
        for signal in signals:
            signal_states.append(f"{signal['id']}:{signal.get('state', 'RED')}")
            
        bottleneck_loads = []
        for bottleneck in bottlenecks:
            load_ratio = bottleneck.get('current_load', 0) / max(bottleneck.get('max_throughput', 1), 1)
            bottleneck_loads.append(f"{bottleneck['id']}:{load_ratio:.2f}")
        
        state = f"P{priority_counts['1']}-{priority_counts['2']}-{priority_counts['3']}_S{len(signal_states)}_B{len(bottleneck_loads)}"
        return state
    
    def get_possible_actions(self, scenario_data: Dict) -> List[Dict]:
        """
        Get all possible actions the agent can take
        """
        actions = []
        
        if not scenario_data:
            return actions
            
        signals = scenario_data.get('signals', [])
        trains = scenario_data.get('trains', [])
        
        # Signal control actions with priority awareness
        for signal in signals:
            current_state = signal.get('state', 'RED')
            track_id = signal.get('track')
            
            # Find highest priority train on this track
            max_priority = 0
            for train in trains:
                if train.get('location', {}).get('track') == track_id:
                    max_priority = max(max_priority, train.get('priority_value', 1))
            
            if current_state == 'RED':
                actions.append({
                    'type': 'signal_change',
                    'signal_id': signal['id'],
                    'new_state': 'GREEN',
                    'priority': max_priority + 2  # Higher priority for opening signals
                })
            elif current_state == 'GREEN' and max_priority < 3:  # Don't close signals for high-priority trains
                actions.append({
                    'type': 'signal_change',
                    'signal_id': signal['id'],
                    'new_state': 'RED',
                    'priority': 1
                })
        
        # Train control actions
        for train in trains:
            current_state = train.get('state', 'waiting')
            if current_state == 'waiting':
                actions.append({
                    'type': 'train_start',
                    'train_id': train['id'],
                    'priority': train.get('priority_value', 1)
                })
            elif current_state == 'moving':
                actions.append({
                    'type': 'train_stop',
                    'train_id': train['id'],
                    'priority': train.get('priority_value', 1)
                })
        
        # No action (wait)
        actions.append({
            'type': 'no_action',
            'priority': 0
        })
        
        return actions
    
    def calculate_reward(self, scenario_data: Dict, previous_state: str, action: Dict) -> float:
        """
        Calculate reward based on current scenario state
        """
        if not scenario_data:
            return -10.0  # Penalty for invalid state
            
        reward = 0.0
        trains = scenario_data.get('trains', [])
        bottlenecks = scenario_data.get('bottlenecks', [])
        
        # Reward for train progress
        moving_trains = [t for t in trains if t.get('state') == 'moving']
        arrived_trains = [t for t in trains if t.get('state') == 'arrived']
        
        # Higher priority trains get more reward
        for train in moving_trains:
            priority_value = train.get('priority_value', 1)
            reward += priority_value * 2.0
            
        for train in arrived_trains:
            priority_value = train.get('priority_value', 1)
            reward += priority_value * 10.0  # Big reward for completion
            
        # Penalty for bottleneck congestion
        for bottleneck in bottlenecks:
            load_ratio = bottleneck.get('current_load', 0) / max(bottleneck.get('max_throughput', 1), 1)
            if load_ratio > 1.0:
                reward -= 5.0 * (load_ratio - 1.0)  # Penalty for overcongestion
                
        # Penalty for stopped trains
        waiting_trains = [t for t in trains if t.get('state') == 'waiting']
        reward -= len(waiting_trains) * 0.5
        
        return reward
    
    def choose_action(self, scenario_data: Dict) -> Optional[Dict]:
        """
        Choose best action using priority-aware strategy
        """
        state = self.get_state_representation(scenario_data)
        possible_actions = self.get_possible_actions(scenario_data)
        
        if not possible_actions:
            return None
        
        # Priority-based action selection (less random, more strategic)
        if random.random() < 0.05:  # Reduced exploration for better decisions
            # Limited exploration: prioritize high-priority train actions
            high_priority_actions = [a for a in possible_actions if a.get('priority', 0) >= 3]
            if high_priority_actions:
                action = random.choice(high_priority_actions)
            else:
                action = random.choice(possible_actions)
        else:
            # Strategic exploitation: choose best action with priority weighting
            action = self._get_best_action(state, possible_actions)
            
        return action
    
    def _get_best_action(self, state: str, possible_actions: List[Dict]) -> Dict:
        """
        Get the best action based on Q-values
        """
        if state not in self.q_table:
            # Initialize Q-values for new state
            self.q_table[state] = {}
            
        best_action = possible_actions[0]
        best_value = float('-inf')
        
        for action in possible_actions:
            action_key = self._action_to_key(action)
            q_value = self.q_table[state].get(action_key, 0.0)
            
            # Strong priority weighting for better decisions
            priority_bonus = action.get('priority', 0) * 1.0  # Increased priority influence
            total_value = q_value + priority_bonus
            
            if total_value > best_value:
                best_value = total_value
                best_action = action
                
        return best_action
    
    def update_q_table(self, old_state: str, action: Dict, reward: float, new_state: str):
        """
        Update Q-table using Q-learning formula
        """
        if old_state not in self.q_table:
            self.q_table[old_state] = {}
            
        if new_state not in self.q_table:
            self.q_table[new_state] = {}
            
        action_key = self._action_to_key(action)
        
        # Current Q-value
        current_q = self.q_table[old_state].get(action_key, 0.0)
        
        # Maximum Q-value for next state
        max_next_q = max(self.q_table[new_state].values()) if self.q_table[new_state] else 0.0
        
        # Q-learning update
        new_q = current_q + self.learning_rate * (reward + self.discount_factor * max_next_q - current_q)
        
        self.q_table[old_state][action_key] = new_q
    
    def _action_to_key(self, action: Dict) -> str:
        """
        Convert action dictionary to string key for Q-table
        """
        action_type = action.get('type', 'unknown')
        
        if action_type == 'signal_change':
            return f"signal_{action.get('signal_id')}_{action.get('new_state')}"
        elif action_type == 'train_start':
            return f"train_start_{action.get('train_id')}"
        elif action_type == 'train_stop':
            return f"train_stop_{action.get('train_id')}"
        else:
            return action_type
    
    def get_optimization_decision(self, scenario_data: Dict) -> Dict:
        """
        Main function to get RL agent's decision for optimization
        """
        current_state = self.get_state_representation(scenario_data)
        chosen_action = self.choose_action(scenario_data)
        
        if not chosen_action:
            return {
                "success": True,
                "actions": [],
                "confidence": 0.0,
                "reasoning": "No valid actions available",
                "state": current_state,
                "timestamp": datetime.now().isoformat()
            }
        
        # Calculate confidence based on Q-value
        action_key = self._action_to_key(chosen_action)
        q_value = self.q_table.get(current_state, {}).get(action_key, 0.0)
        confidence = min(max(q_value / 10.0 + 50.0, 0.0), 100.0)  # Normalize to 0-100
        
        # Generate reasoning
        reasoning = self._generate_reasoning(chosen_action, scenario_data)
        
        # Convert action to the format expected by web server
        formatted_action = self._format_action_for_server(chosen_action)
        
        decision = {
            "success": True,
            "actions": [formatted_action] if formatted_action else [],
            "confidence": confidence,
            "reasoning": reasoning,
            "state": current_state,
            "timestamp": datetime.now().isoformat(),
            "q_value": q_value
        }
        
        # Record action for learning
        self.action_history.append({
            "state": current_state,
            "action": chosen_action,
            "timestamp": datetime.now().isoformat()
        })
        
        return decision
    
    def _format_action_for_server(self, action: Dict) -> Optional[Dict]:
        """
        Format action for the web server's expected format
        """
        action_type = action.get('type')
        
        if action_type == 'signal_change':
            return {
                'type': 'change_signal',
                'signal_id': action.get('signal_id'),
                'state': action.get('new_state')
            }
        elif action_type == 'train_start':
            return {
                'type': 'start_train',
                'train_id': action.get('train_id')
            }
        elif action_type == 'train_stop':
            return {
                'type': 'stop_train',
                'train_id': action.get('train_id')
            }
        elif action_type == 'no_action':
            return None  # No action to execute
        
        return None
    
    def _generate_reasoning(self, action: Dict, scenario_data: Dict) -> str:
        """
        Generate human-readable reasoning for the chosen action
        """
        action_type = action.get('type', 'unknown')
        
        if action_type == 'signal_change':
            signal_id = action.get('signal_id')
            new_state = action.get('new_state')
            if new_state == 'GREEN':
                return f"Opening signal {signal_id} to allow train movement and reduce bottleneck"
            else:
                return f"Closing signal {signal_id} to prevent collision or manage traffic flow"
                
        elif action_type == 'train_start':
            train_id = action.get('train_id')
            train_info = next((t for t in scenario_data.get('trains', []) if t['id'] == train_id), None)
            if train_info:
                priority = train_info.get('priority_value', 1)
                return f"Starting {train_id} (priority {priority}) to optimize overall traffic flow"
            return f"Starting train {train_id}"
            
        elif action_type == 'train_stop':
            train_id = action.get('train_id')
            return f"Stopping {train_id} to avoid bottleneck or allow higher priority trains"
            
        elif action_type == 'no_action':
            return "Maintaining current state - no immediate optimization needed"
            
        return f"Executing {action_type} for traffic optimization"
    
    def save_model(self, filepath: str):
        """
        Save the Q-table to file
        """
        model_data = {
            "q_table": self.q_table,
            "learning_rate": self.learning_rate,
            "discount_factor": self.discount_factor,
            "epsilon": self.epsilon,
            "action_history": self.action_history[-100:]  # Keep last 100 actions
        }
        
        with open(filepath, 'w') as f:
            json.dump(model_data, f, indent=2)
    
    def load_model(self, filepath: str):
        """
        Load Q-table from file
        """
        try:
            with open(filepath, 'r') as f:
                model_data = json.load(f)
                
            self.q_table = model_data.get('q_table', {})
            self.learning_rate = model_data.get('learning_rate', 0.1)
            self.discount_factor = model_data.get('discount_factor', 0.95)
            self.epsilon = model_data.get('epsilon', 0.1)
            self.action_history = model_data.get('action_history', [])
            
            return True
        except Exception as e:
            print(f"Error loading model: {e}")
            return False

# Global RL agent instance
rl_agent = RailwayRLAgent()

def get_rl_decision(scenario_data: Dict) -> Dict:
    """
    Main interface function for getting RL agent decisions
    """
    return rl_agent.get_optimization_decision(scenario_data)

if __name__ == "__main__":
    # Test the RL agent with sample data
    sample_scenario = {
        "trains": [
            {"id": "TR1", "priority_value": 1, "state": "waiting"},
            {"id": "TR2", "priority_value": 3, "state": "moving"}
        ],
        "signals": [
            {"id": "S1", "state": "RED"},
            {"id": "S2", "state": "GREEN"}
        ],
        "bottlenecks": [
            {"id": "B1", "current_load": 2, "max_throughput": 1}
        ]
    }
    
    decision = get_rl_decision(sample_scenario)
    print("RL Agent Decision:")
    print(json.dumps(decision, indent=2))