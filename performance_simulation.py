#!/usr/bin/env python3
"""
Performance Simulation Tool for DAG Visualization and LQN Analysis

This tool loads DAG files from JSON format, visualizes the DAG structure,
simulates performance using LQN (Layered Queueing Network) methodologies,
and generates performance reports with latency heatmaps.

Usage:
    python performance_simulation.py <dag_file.json>
"""

import json
import argparse
import math
import networkx as nx
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Node:
    """Represents a node in the DAG"""
    id: str
    name: str
    type: str
    replicas: int
    threads: int
    cpu_cores: int
    mhz: int
    service_demand_ms: float
    cv: float

    @property
    def effective_servers(self) -> int:
        """Calculate effective number of servers (replicas * threads)"""
        return max(1, self.replicas * self.threads)


@dataclass
class Edge:
    """Represents an edge in the DAG"""
    src: str
    dst: str
    type: str
    visit_ratio: float
    branch_probability: Optional[float] = None


@dataclass
class WorkloadInfo:
    """Workload configuration"""
    arrival_rate_rps: float
    think_time_ms: float
    burst_cv: float


@dataclass
class SimulationResult:
    """Results from LQN simulation"""
    node_metrics: Dict[str, Dict[str, float]]
    end_to_end_latency: float
    total_throughput: float
    bottleneck_nodes: List[str]


class DAGParser:
    """Parser for DAG JSON files"""

    @staticmethod
    def load_dag(file_path: str) -> Tuple[Dict[str, Node], List[Edge], WorkloadInfo]:
        """Load DAG from JSON file"""
        with open(file_path, 'r') as f:
            data = json.load(f)

        # Parse nodes
        nodes = {}
        for node_data in data.get('nodes', []):
            processor = node_data.get('processor', {})
            service_demand = node_data.get('service_demand_ms', {})

            node = Node(
                id=node_data['id'],
                name=node_data.get('name', node_data['id']),
                type=node_data.get('type', 'service'),
                replicas=node_data.get('replicas', 1),
                threads=node_data.get('threads', 1),
                cpu_cores=processor.get('cpu_cores', 1),
                mhz=processor.get('mhz', 2400),
                service_demand_ms=service_demand.get('mean', 1.0),
                cv=service_demand.get('cv', 0.5)
            )
            nodes[node.id] = node

        # Parse edges
        edges = []
        for edge_data in data.get('edges', []):
            edge = Edge(
                src=edge_data['from'],
                dst=edge_data['to'],
                type=edge_data.get('type', 'sync_call'),
                visit_ratio=edge_data.get('visit_ratio', 1.0),
                branch_probability=edge_data.get('branch_probability')
            )
            edges.append(edge)

        # Parse workload
        workload_data = data.get('workload', {})
        workload = WorkloadInfo(
            arrival_rate_rps=workload_data.get('arrival_rate_rps', 1.0),
            think_time_ms=workload_data.get('think_time_ms', 0.0),
            burst_cv=workload_data.get('burstiness', {}).get('cv', 1.0)
        )

        return nodes, edges, workload


class LQNSimulator:
    """LQN simulation using Mean Value Analysis approximation"""

    def __init__(self, nodes: Dict[str, Node], edges: List[Edge], workload: WorkloadInfo):
        self.nodes = nodes
        self.edges = edges
        self.workload = workload
        self.visit_counts = {}
        self.node_metrics = {}

    def simulate(self, debug: bool = False) -> SimulationResult:
        """Run LQN simulation using MVA approximation"""
        # Calculate visit frequencies
        self._calculate_visit_frequencies()

        # Debug output for visit frequencies
        if debug:
            print("\nVISIT FREQUENCIES (per request):")
            print("-" * 50)
            for node_id, visit_freq in self.visit_counts.items():
                node_name = self.nodes[node_id].name
                print(f"  {node_name:<25} {visit_freq:.4f}")
            print()

        # Simulate each node using M/M/c approximation
        self._simulate_nodes()

        # Calculate end-to-end metrics
        end_to_end_latency = self._calculate_end_to_end_latency(debug=debug)
        total_throughput = self.workload.arrival_rate_rps
        bottlenecks = self._identify_bottlenecks()

        return SimulationResult(
            node_metrics=self.node_metrics,
            end_to_end_latency=end_to_end_latency,
            total_throughput=total_throughput,
            bottleneck_nodes=bottlenecks
        )

    def _calculate_visit_frequencies(self):
        """Calculate visit frequencies for each node using topological sort"""
        # Initialize visit counts
        for node_id in self.nodes:
            self.visit_counts[node_id] = 0.0

        # Find client/entry nodes and set their visit count to 1.0
        client_nodes = [n for n in self.nodes.values() if n.type == 'client']
        if client_nodes:
            self.visit_counts[client_nodes[0].id] = 1.0

        # Create adjacency list and incoming edge mapping
        outgoing_edges = {}  # src -> [(dst, visit_ratio), ...]
        incoming_edges = {}  # dst -> [(src, visit_ratio), ...]

        for edge in self.edges:
            if edge.src not in outgoing_edges:
                outgoing_edges[edge.src] = []
            outgoing_edges[edge.src].append((edge.dst, edge.visit_ratio))

            if edge.dst not in incoming_edges:
                incoming_edges[edge.dst] = []
            incoming_edges[edge.dst].append((edge.src, edge.visit_ratio))

        # Perform topological sort to process nodes in dependency order
        topo_order = self._topological_sort(outgoing_edges)

        # Propagate visit frequencies in topological order
        for node_id in topo_order:
            if node_id in incoming_edges:
                # Calculate visit frequency as sum of (source_visits * visit_ratio)
                total_visits = 0.0
                for src_node, visit_ratio in incoming_edges[node_id]:
                    source_visits = self.visit_counts.get(src_node, 0.0)
                    total_visits += source_visits * visit_ratio

                # Only update if not a client node (client nodes keep their initial value)
                if self.nodes[node_id].type != 'client':
                    self.visit_counts[node_id] = total_visits

    def _topological_sort(self, outgoing_edges: Dict[str, List[Tuple[str, float]]]) -> List[str]:
        """Perform topological sort using Kahn's algorithm"""
        # Calculate in-degree for each node
        in_degree = {node_id: 0 for node_id in self.nodes}

        for src in outgoing_edges:
            for dst, _ in outgoing_edges[src]:
                in_degree[dst] += 1

        # Initialize queue with nodes that have no incoming edges
        queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            # Remove a node with no incoming edges
            current = queue.pop(0)
            result.append(current)

            # For each neighbor of the current node
            if current in outgoing_edges:
                for neighbor, _ in outgoing_edges[current]:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        queue.append(neighbor)

        return result

    def _simulate_nodes(self):
        """Simulate each node using M/M/c queueing model"""
        for node_id, node in self.nodes.items():
            if node.type == 'client':
                # Client nodes don't have queueing delays
                self.node_metrics[node_id] = {
                    'residence_time_ms': node.service_demand_ms,
                    'utilization': 0.0,
                    'queue_length': 0.0,
                    'throughput': self.workload.arrival_rate_rps
                }
                continue

            # Calculate arrival rate to this node
            visit_freq = self.visit_counts.get(node_id, 0.0)
            arrival_rate = self.workload.arrival_rate_rps * visit_freq

            if arrival_rate <= 0:
                self.node_metrics[node_id] = {
                    'residence_time_ms': 0.0,
                    'utilization': 0.0,
                    'queue_length': 0.0,
                    'throughput': 0.0
                }
                continue

            # M/M/c simulation
            service_rate = 1000.0 / node.service_demand_ms  # requests per second
            num_servers = node.effective_servers

            # Calculate utilization
            rho = arrival_rate / (num_servers * service_rate)

            if rho >= 1.0:
                # System is unstable - approximate with high values
                residence_time = 1000.0 * node.service_demand_ms  # Very high delay
                utilization = 1.0
                queue_length = 100.0
            else:
                # Calculate Erlang-C probability (waiting probability)
                pw = self._erlang_c(num_servers, arrival_rate, service_rate)

                # Calculate waiting time and residence time
                waiting_time_s = pw / (num_servers * service_rate - arrival_rate)
                service_time_s = 1.0 / service_rate
                residence_time_s = waiting_time_s + service_time_s
                residence_time = residence_time_s * 1000.0  # Convert to ms

                utilization = rho
                queue_length = arrival_rate * residence_time_s  # Little's Law

            self.node_metrics[node_id] = {
                'residence_time_ms': residence_time,
                'utilization': utilization,
                'queue_length': queue_length,
                'throughput': arrival_rate,
                'arrival_rate': arrival_rate,
                'visit_frequency': visit_freq
            }

    def _erlang_c(self, c: int, arrival_rate: float, service_rate: float) -> float:
        """Calculate Erlang-C waiting probability for M/M/c queue"""
        if c <= 0:
            return 1.0

        rho = arrival_rate / (c * service_rate)
        if rho >= 1.0:
            return 1.0

        # Use approximation for large c to avoid numerical issues
        if c > 50:
            return min(0.1, rho)

        try:
            # Calculate Erlang-C formula
            a = arrival_rate / service_rate
            sum_term = sum((a ** k) / math.factorial(k) for k in range(c))
            last_term = (a ** c) / (math.factorial(c) * (1 - rho))
            p0 = 1.0 / (sum_term + last_term)
            pw = last_term * p0
            return max(0.0, min(1.0, pw))
        except (OverflowError, ValueError):
            return min(0.1, rho)

    def _calculate_end_to_end_latency(self, debug: bool = False) -> float:
        """Calculate end-to-end latency by summing residence times weighted by visit frequencies"""
        total_latency = 0.0

        if debug:
            print("END-TO-END LATENCY BREAKDOWN:")
            print("-" * 60)
            print(f"{'Node':<25} {'Visit Freq':<12} {'Res Time':<12} {'Contribution':<12}")
            print("-" * 60)

        for node_id, metrics in self.node_metrics.items():
            if self.nodes[node_id].type != 'client':
                visit_freq = self.visit_counts.get(node_id, 0.0)  # Use visit_counts instead of metrics
                residence_time = metrics.get('residence_time_ms', 0.0)
                contribution = residence_time * visit_freq
                total_latency += contribution

                if debug and contribution > 0.01:  # Only show significant contributions
                    node_name = self.nodes[node_id].name[:24]
                    print(f"{node_name:<25} {visit_freq:<12.4f} {residence_time:<12.2f} {contribution:<12.2f}")

        if debug:
            print("-" * 60)
            print(f"{'TOTAL LATENCY':<25} {'':<12} {'':<12} {total_latency:<12.2f}")
            print()

        return total_latency

    def _identify_bottlenecks(self) -> List[str]:
        """Identify bottleneck nodes (highest utilization or residence time)"""
        bottlenecks = []
        max_utilization = 0.0

        for node_id, metrics in self.node_metrics.items():
            if self.nodes[node_id].type != 'client':
                utilization = metrics.get('utilization', 0.0)
                if utilization > max_utilization:
                    max_utilization = utilization

        # Find nodes with utilization close to maximum
        threshold = max(0.7, max_utilization * 0.9)
        for node_id, metrics in self.node_metrics.items():
            if self.nodes[node_id].type != 'client':
                utilization = metrics.get('utilization', 0.0)
                if utilization >= threshold:
                    bottlenecks.append(node_id)

        return bottlenecks


class DAGVisualizer:
    """Visualize DAG and performance results"""

    # Define architectural layer hierarchy (top to bottom)
    LAYER_HIERARCHY = {
        'client': 0,           # Top layer: Client applications
        'api_gateway': 1,      # API gateways and load balancers
        'load_balancer': 1,
        'decision': 2,         # Decision nodes
        'service': 3,          # Core services and functions
        'function': 3,
        'message_broker': 4,   # Message queues and brokers
        'queue': 4,
        'cache': 5,           # Caching layer
        'db': 6,              # Bottom layer: Databases and external services
        'external_service': 6
    }

    def __init__(self, nodes: Dict[str, Node], edges: List[Edge]):
        self.nodes = nodes
        self.edges = edges
        self.graph = self._create_networkx_graph()

    def _create_networkx_graph(self) -> nx.DiGraph:
        """Create NetworkX directed graph from nodes and edges"""
        G = nx.DiGraph()

        # Add nodes
        for node in self.nodes.values():
            G.add_node(node.id,
                      name=node.name,
                      type=node.type,
                      servers=node.effective_servers)

        # Add edges
        for edge in self.edges:
            G.add_edge(edge.src, edge.dst,
                      type=edge.type,
                      visit_ratio=edge.visit_ratio)

        return G

    def visualize_dag_structure(self, title: str = "DAG Structure"):
        """Visualize the basic DAG structure with hierarchical top-down layout"""
        plt.figure(figsize=(16, 12))

        # Use hierarchical layout
        pos = self._get_hierarchical_layout()

        # Node colors by type with improved color scheme
        node_colors = []
        for node_id in self.graph.nodes():
            node_type = self.nodes[node_id].type
            if node_type == 'client':
                node_colors.append('#87CEEB')       # Sky blue - Client
            elif node_type == 'api_gateway':
                node_colors.append('#FFA500')       # Orange - API Gateway
            elif node_type == 'load_balancer':
                node_colors.append('#FF8C00')       # Dark orange - Load Balancer
            elif node_type == 'decision':
                node_colors.append('#FFD700')       # Gold - Decision nodes
            elif node_type in ['service', 'function']:
                node_colors.append('#90EE90')       # Light green - Services
            elif node_type in ['message_broker', 'queue']:
                node_colors.append('#DDA0DD')       # Plum - Message brokers
            elif node_type == 'cache':
                node_colors.append('#FFFF99')       # Light yellow - Cache
            elif node_type == 'db':
                node_colors.append('#FFB6C1')       # Light pink - Databases
            elif node_type == 'external_service':
                node_colors.append('#FF6B6B')       # Light red - External services
            else:
                node_colors.append('#D3D3D3')       # Light gray - Unknown

        # Create node labels with truncated names for better visibility
        node_labels = {}
        for node_id in self.graph.nodes():
            name = self.nodes[node_id].name
            # Truncate long names and add line breaks for better fit
            if len(name) > 15:
                words = name.split()
                if len(words) > 1:
                    mid = len(words) // 2
                    label = '\n'.join([' '.join(words[:mid]), ' '.join(words[mid:])])
                else:
                    label = name[:15] + '...'
            else:
                label = name
            node_labels[node_id] = label

        # Draw the graph
        nx.draw(self.graph, pos,
                with_labels=True,
                labels=node_labels,
                node_color=node_colors,
                node_size=3500,
                font_size=7,
                font_weight='bold',
                arrows=True,
                arrowsize=25,
                edge_color='#666666',
                arrowstyle='->',
                width=2)

        plt.title(title, fontsize=18, fontweight='bold', pad=20)
        plt.axis('off')
        plt.subplots_adjust(top=0.9, bottom=0.1, left=0.1, right=0.9)
        plt.show()

    def visualize_performance_heatmap(self, simulation_result: SimulationResult,
                                    title: str = "Performance Heatmap"):
        """Visualize performance results as a heatmap on the DAG with hierarchical layout"""
        # Create two subplots: one for utilization, one for residence time
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(24, 12))

        # Get hierarchical layout
        pos = self._get_hierarchical_layout()

        # Extract performance metrics
        utilizations = []
        residence_times = []
        node_labels = {}

        for node_id in self.graph.nodes():
            if node_id in simulation_result.node_metrics:
                metrics = simulation_result.node_metrics[node_id]
                utilizations.append(metrics.get('utilization', 0.0))
                residence_times.append(metrics.get('residence_time_ms', 0.0))
            else:
                utilizations.append(0.0)
                residence_times.append(0.0)

            # Create better labels for heatmap
            name = self.nodes[node_id].name
            if len(name) > 12:
                words = name.split()
                if len(words) > 1:
                    mid = len(words) // 2
                    label = '\n'.join([' '.join(words[:mid]), ' '.join(words[mid:])])
                else:
                    label = name[:12] + '...'
            else:
                label = name
            node_labels[node_id] = label

        # Normalize values for color mapping
        util_norm = plt.Normalize(vmin=0, vmax=max(utilizations) if utilizations else 1)
        rt_norm = plt.Normalize(vmin=0, vmax=max(residence_times) if residence_times else 1)

        # Plot utilization heatmap
        util_colors = plt.cm.Reds(util_norm(utilizations))
        nx.draw(self.graph, pos, ax=ax1,
                with_labels=True,
                labels=node_labels,
                node_color=util_colors,
                node_size=4000,
                font_size=7,
                font_weight='bold',
                arrows=True,
                arrowsize=25,
                edge_color='#666666',
                arrowstyle='->',
                width=2)

        ax1.set_title("Utilization Heatmap", fontsize=16, fontweight='bold', pad=20)
        ax1.axis('off')

        # Add colorbar for utilization
        sm1 = plt.cm.ScalarMappable(cmap=plt.cm.Reds, norm=util_norm)
        sm1.set_array([])
        cbar1 = plt.colorbar(sm1, ax=ax1, fraction=0.046, pad=0.04)
        cbar1.set_label('Utilization (%)', rotation=270, labelpad=20, fontsize=12)

        # Plot residence time heatmap
        rt_colors = plt.cm.Blues(rt_norm(residence_times))
        nx.draw(self.graph, pos, ax=ax2,
                with_labels=True,
                labels=node_labels,
                node_color=rt_colors,
                node_size=4000,
                font_size=7,
                font_weight='bold',
                arrows=True,
                arrowsize=25,
                edge_color='#666666',
                arrowstyle='->',
                width=2)

        ax2.set_title("Residence Time Heatmap", fontsize=16, fontweight='bold', pad=20)
        ax2.axis('off')

        # Add colorbar for residence time
        sm2 = plt.cm.ScalarMappable(cmap=plt.cm.Blues, norm=rt_norm)
        sm2.set_array([])
        cbar2 = plt.colorbar(sm2, ax=ax2, fraction=0.046, pad=0.04)
        cbar2.set_label('Residence Time (ms)', rotation=270, labelpad=20, fontsize=12)

        plt.suptitle(title, fontsize=18, fontweight='bold', y=0.95)
        plt.subplots_adjust(top=0.88, bottom=0.1, left=0.05, right=0.95, wspace=0.1)
        plt.show()

    def _get_hierarchical_layout(self) -> Dict:
        """Create a hierarchical top-down layout based on architectural layers"""
        # Group nodes by their architectural layer
        layers = {}
        for node_id, node in self.nodes.items():
            layer = self.LAYER_HIERARCHY.get(node.type, 3)  # Default to service layer
            if layer not in layers:
                layers[layer] = []
            layers[layer].append(node_id)

        # Calculate positions
        pos = {}
        layer_height = 2.0  # Vertical spacing between layers
        node_width = 3.0    # Horizontal spacing between nodes

        # Process each layer from top (0) to bottom
        for layer_num in sorted(layers.keys()):
            nodes_in_layer = layers[layer_num]
            num_nodes = len(nodes_in_layer)

            # Calculate Y position (top to bottom)
            y_pos = -layer_num * layer_height

            # Calculate X positions to center the layer
            if num_nodes == 1:
                x_positions = [0.0]
            else:
                total_width = (num_nodes - 1) * node_width
                start_x = -total_width / 2
                x_positions = [start_x + i * node_width for i in range(num_nodes)]

            # Assign positions to nodes in this layer
            for i, node_id in enumerate(nodes_in_layer):
                pos[node_id] = (x_positions[i], y_pos)

        # If graphviz is available, try to improve the layout while maintaining layers
        try:
            # Use graphviz for initial positioning but override Y coordinates
            graphviz_pos = nx.nx_agraph.graphviz_layout(self.graph, prog='dot')

            # Keep graphviz X positions but use our hierarchical Y positions
            for node_id in pos:
                if node_id in graphviz_pos:
                    pos[node_id] = (graphviz_pos[node_id][0], pos[node_id][1])
        except:
            # Continue with our custom layout if graphviz is not available
            pass

        return pos


class ReportGenerator:
    """Generate performance reports"""

    @staticmethod
    def generate_report(simulation_result: SimulationResult,
                       nodes: Dict[str, Node],
                       workload: WorkloadInfo) -> str:
        """Generate a comprehensive performance report"""
        report = []
        report.append("=" * 60)
        report.append("LQN PERFORMANCE SIMULATION REPORT")
        report.append("=" * 60)
        report.append("")

        # System overview
        report.append("SYSTEM OVERVIEW:")
        report.append(f"  Arrival Rate: {workload.arrival_rate_rps:.1f} requests/second")
        report.append(f"  End-to-End Latency: {simulation_result.end_to_end_latency:.2f} ms")
        report.append(f"  Total Throughput: {simulation_result.total_throughput:.1f} requests/second")
        report.append(f"  Number of Nodes: {len(nodes)}")
        report.append("")

        # Bottleneck analysis
        if simulation_result.bottleneck_nodes:
            report.append("BOTTLENECK ANALYSIS:")
            for node_id in simulation_result.bottleneck_nodes:
                node = nodes[node_id]
                metrics = simulation_result.node_metrics[node_id]
                report.append(f"  ⚠️  {node.name} ({node_id}):")
                report.append(f"      Utilization: {metrics['utilization']:.1%}")
                report.append(f"      Residence Time: {metrics['residence_time_ms']:.2f} ms")
                report.append(f"      Servers: {node.effective_servers}")
        else:
            report.append("BOTTLENECK ANALYSIS: No significant bottlenecks detected")
        report.append("")

        # Detailed node metrics
        report.append("DETAILED NODE METRICS:")
        report.append("-" * 60)
        report.append(f"{'Node':<20} {'Type':<12} {'Util%':<8} {'ResTime(ms)':<12} {'Servers':<8}")
        report.append("-" * 60)

        # Sort nodes by utilization
        sorted_nodes = sorted(simulation_result.node_metrics.items(),
                            key=lambda x: x[1].get('utilization', 0.0),
                            reverse=True)

        for node_id, metrics in sorted_nodes:
            node = nodes[node_id]
            if node.type != 'client':
                util_pct = metrics.get('utilization', 0.0) * 100
                res_time = metrics.get('residence_time_ms', 0.0)
                servers = node.effective_servers
                node_name = node.name[:19]  # Truncate if too long

                report.append(f"{node_name:<20} {node.type:<12} {util_pct:>6.1f}% {res_time:>10.2f} {servers:>7}")

        report.append("")

        # Performance recommendations
        report.append("PERFORMANCE RECOMMENDATIONS:")
        recommendations = ReportGenerator._generate_recommendations(
            simulation_result, nodes)
        for rec in recommendations:
            report.append(f"  • {rec}")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)

    @staticmethod
    def _generate_recommendations(simulation_result: SimulationResult,
                                nodes: Dict[str, Node]) -> List[str]:
        """Generate performance optimization recommendations"""
        recommendations = []

        # Check for high utilization nodes
        for node_id, metrics in simulation_result.node_metrics.items():
            if nodes[node_id].type == 'client':
                continue

            utilization = metrics.get('utilization', 0.0)
            residence_time = metrics.get('residence_time_ms', 0.0)

            if utilization > 0.8:
                node_name = nodes[node_id].name
                recommendations.append(
                    f"Scale up '{node_name}' - high utilization ({utilization:.1%})")

            if residence_time > 100:
                node_name = nodes[node_id].name
                recommendations.append(
                    f"Optimize '{node_name}' - high response time ({residence_time:.1f}ms)")

        # Check for external service bottlenecks
        for node_id, node in nodes.items():
            if node.type == 'external_service':
                metrics = simulation_result.node_metrics.get(node_id, {})
                if metrics.get('utilization', 0.0) > 0.5:
                    recommendations.append(
                        f"Consider caching for external service '{node.name}'")

        if not recommendations:
            recommendations.append("System performance appears optimal")

        return recommendations


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='LQN Performance Simulation Tool')
    parser.add_argument('dag_file', help='Path to DAG JSON file')
    parser.add_argument('--no-viz', action='store_true',
                       help='Skip visualization (report only)')
    parser.add_argument('--debug', action='store_true',
                       help='Show debug information including visit frequencies')

    args = parser.parse_args()

    # Verify file exists
    if not Path(args.dag_file).exists():
        print(f"Error: File '{args.dag_file}' not found")
        return 1

    print(f"Loading DAG from: {args.dag_file}")

    try:
        # Load DAG
        nodes, edges, workload = DAGParser.load_dag(args.dag_file)
        print(f"Loaded {len(nodes)} nodes and {len(edges)} edges")

        # Run simulation
        print("Running LQN simulation...")
        simulator = LQNSimulator(nodes, edges, workload)
        results = simulator.simulate(debug=args.debug)

        # Generate and display report
        report = ReportGenerator.generate_report(results, nodes, workload)
        print(report)

        # Visualizations
        if not args.no_viz:
            print("\nGenerating visualizations...")
            visualizer = DAGVisualizer(nodes, edges)

            # Show DAG structure
            visualizer.visualize_dag_structure("DAG Structure")

            # Show performance heatmap
            visualizer.visualize_performance_heatmap(results, "Performance Analysis")

        print("\nSimulation completed successfully!")
        return 0

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())