import logging
import numpy as np
import pandas as pd
import networkx as nx
from typing import Dict, Any, Tuple
from django.utils import timezone
from datetime import timedelta
from sklearn.ensemble import IsolationForest
from .models import Account, TransactionEvent, MarketListing, VirtualItem

logger = logging.getLogger(__name__)

class FraudRiskEngine:
    """
    Production-grade Fraud Risk Engine combining:
    1. Trade Velocity Rolling Z-Scores (1h / 24h)
    2. Market Price Outlier Deviation
    3. Directed Network Graph Topology & Mule Centrality (NetworkX)
    4. Isolation Forest Multivariate Anomaly Detection (Scikit-Learn)
    """

    def __init__(self):
        self.iso_forest = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42
        )
        self._is_ml_fitted = False
        self._fit_default_isolation_forest()

    def _fit_default_isolation_forest(self):
        """Fit Isolation Forest on synthetic baseline normal vs anomaly data."""
        np.random.seed(42)
        # Normal player baseline feature matrix:
        # [velocity_z_1h, velocity_z_24h, price_dev_ratio, out_in_ratio, hub_centrality, amount]
        normal_samples = np.random.normal(loc=[0.2, 0.3, 0.05, 1.0, 0.02, 250], scale=[0.3, 0.3, 0.05, 0.3, 0.01, 150], size=(300, 6))
        normal_samples = np.clip(normal_samples, a_min=0, a_max=None)
        
        # Mule/RMT anomaly baseline samples
        anomaly_samples = np.array([
            [4.5, 5.2, 0.95, 12.0, 0.85, 150000],
            [3.8, 4.1, 0.88, 8.5,  0.72, 80000],
            [5.0, 6.0, 0.99, 15.0, 0.91, 300000],
            [2.9, 3.5, 0.70, 6.0,  0.55, 45000],
            [6.2, 7.1, 0.90, 20.0, 0.95, 500000],
        ])
        
        training_data = np.vstack([normal_samples, anomaly_samples])
        self.iso_forest.fit(training_data)
        self._is_ml_fitted = True

    def calculate_velocity_zscores(self, sender: Account) -> Tuple[float, float]:
        """
        Calculates trade frequency rolling z-scores for 1-hour and 24-hour windows.
        """
        now = timezone.now()
        h1_ago = now - timedelta(hours=1)
        h24_ago = now - timedelta(hours=24)

        # Sent transactions in last 24h
        tx_24h = list(TransactionEvent.objects.filter(
            sender=sender,
            created_at__gte=h24_ago
        ).values('created_at', 'currency_amount'))

        if not tx_24h:
            return 0.0, 0.0

        df = pd.DataFrame(tx_24h)
        df['created_at'] = pd.to_datetime(df['created_at'])

        count_24h = len(df)
        count_1h = len(df[df['created_at'] >= h1_ago])

        # Global population baseline statistics (fallback defaults if small dataset)
        all_24h_counts = [
            TransactionEvent.objects.filter(sender_id=acc_id, created_at__gte=h24_ago).count()
            for acc_id in Account.objects.values_list('id', flat=True)[:50]
        ]
        
        mean_24h = np.mean(all_24h_counts) if all_24h_counts else 2.0
        std_24h = np.std(all_24h_counts) if all_24h_counts and np.std(all_24h_counts) > 0 else 1.5

        # 1-hour baseline estimated as 1/12th of 24h
        mean_1h = max(mean_24h / 12.0, 0.5)
        std_1h = max(std_24h / 6.0, 0.5)

        z_1h = float((count_1h - mean_1h) / std_1h)
        z_24h = float((count_24h - mean_24h) / std_24h)

        return max(z_1h, 0.0), max(z_24h, 0.0)

    def calculate_price_deviation(self, item: VirtualItem, unit_price: float) -> float:
        """
        Outlier detection for item trade prices drastically below/above rolling median price.
        """
        if not item or unit_price <= 0:
            return 0.0

        # Query rolling market listing prices
        listings = MarketListing.objects.filter(item=item, is_active=True)
        if listings.exists():
            prices = [float(l.price) for l in listings]
            median_price = float(np.median(prices))
        else:
            median_price = float(item.base_value)

        if median_price <= 0:
            return 0.0

        # Ratio delta: |unit_price - median_price| / median_price
        deviation_ratio = abs(float(unit_price) - median_price) / median_price
        return float(deviation_ratio)

    def analyze_graph_topology(self, sender: Account, receiver: Account) -> Tuple[float, float, Dict[str, Any]]:
        """
        Builds directed transaction graph using NetworkX.
        Calculates out-degree vs in-degree ratio, PageRank centrality, and mule topology metrics.
        """
        G = nx.DiGraph()
        now = timezone.now()
        cutoff = now - timedelta(days=7)

        # Pull recent transaction edges
        recent_txs = TransactionEvent.objects.filter(created_at__gte=cutoff).values(
            'sender_id', 'receiver_id', 'currency_amount'
        )

        for tx in recent_txs:
            u, v, weight = str(tx['sender_id']), str(tx['receiver_id']), float(tx['currency_amount'])
            if G.has_edge(u, v):
                G[u][v]['weight'] += weight
                G[u][v]['count'] += 1
            else:
                G.add_edge(u, v, weight=weight, count=1)

        sender_id_str = str(sender.id)
        receiver_id_str = str(receiver.id)

        if not G.has_node(sender_id_str):
            G.add_node(sender_id_str)
        if not G.has_node(receiver_id_str):
            G.add_node(receiver_id_str)

        # In-degree & Out-degree
        in_degree = G.in_degree(sender_id_str)
        out_degree = G.out_degree(sender_id_str)
        
        # Out/In ratio calculation
        out_in_ratio = (out_degree + 1.0) / (in_degree + 1.0)

        # PageRank centrality measure
        try:
            pagerank = nx.pagerank(G, weight='weight')
            centrality = float(pagerank.get(receiver_id_str, 0.0))
        except Exception:
            centrality = 0.0

        # Mule Star-Topology Check (does sender transfer wealth to a high-degree hub?)
        receiver_in_degree = G.in_degree(receiver_id_str)
        is_star_hub = receiver_in_degree >= 4

        graph_metrics = {
            'sender_in_degree': in_degree,
            'sender_out_degree': out_degree,
            'out_in_ratio': round(out_in_ratio, 3),
            'receiver_in_degree': receiver_in_degree,
            'receiver_centrality': round(centrality, 4),
            'is_star_hub': is_star_hub,
            'total_graph_nodes': G.number_of_nodes(),
            'total_graph_edges': G.number_of_edges(),
        }

        return float(out_in_ratio), float(centrality), graph_metrics

    def evaluate_isolation_forest(self, features: np.ndarray) -> float:
        """
        Runs Scikit-Learn Isolation Forest model on multivariate feature vector.
        Returns normalized anomaly score between 0.0 (normal) and 1.0 (extreme anomaly).
        """
        if not self._is_ml_fitted:
            self._fit_default_isolation_forest()

        raw_score = self.iso_forest.decision_function(features.reshape(1, -1))[0]
        # raw_score < 0 indicates anomaly; > 0 indicates inlier.
        # Normalize into [0.0, 1.0] risk score:
        # Score of -0.2 or lower maps to ~1.0; Score of +0.2 maps to ~0.0
        normalized_risk = 1.0 / (1.0 + np.exp(raw_score * 8.0))
        return float(np.clip(normalized_risk, 0.0, 1.0))

    def evaluate_transaction(
        self,
        sender: Account,
        receiver: Account,
        currency_amount: float,
        item: VirtualItem = None,
        unit_price: float = 0.0
    ) -> Dict[str, Any]:
        """
        Complete Real-Time Risk Engine Evaluation Pipeline.
        Evaluates sub-second risk metrics and returns complete risk breakdown & decision.
        """
        # 1. Velocity Z-Scores
        z_1h, z_24h = self.calculate_velocity_zscores(sender)

        # 2. Market Price Outlier Deviation
        price_dev_ratio = self.calculate_price_deviation(item, unit_price)

        # 3. Directed Graph Traversal & Mule Centrality
        out_in_ratio, receiver_centrality, graph_metrics = self.analyze_graph_topology(sender, receiver)

        # 4. Scikit-Learn Isolation Forest Anomaly Score
        features = np.array([
            z_1h,
            z_24h,
            price_dev_ratio,
            out_in_ratio,
            receiver_centrality * 10.0, # scaled centrality
            float(currency_amount)
        ])
        ml_score = self.evaluate_isolation_forest(features)

        # 5. Composite Heuristic Risk Score Ensemble
        # Weights: Velocity (25%), Price Dev (20%), Graph Centrality/Topology (30%), Isolation Forest (25%)
        norm_z = np.clip((z_1h + z_24h) / 6.0, 0.0, 1.0)
        norm_dev = np.clip(price_dev_ratio, 0.0, 1.0)
        norm_graph = np.clip((receiver_centrality * 15.0) + (1.0 if graph_metrics['is_star_hub'] else 0.0), 0.0, 1.0)

        composite_risk_score = (
            0.25 * norm_z +
            0.20 * norm_dev +
            0.30 * norm_graph +
            0.25 * ml_score
        )

        composite_risk_score = float(np.clip(composite_risk_score, 0.0, 1.0))

        # Quarantine Trigger Threshold: >= 0.85
        should_quarantine = composite_risk_score >= 0.85

        reasons = []
        if z_1h >= 2.5 or z_24h >= 3.0:
            reasons.append(f"High trade velocity (Z-1h: {z_1h:.2f}, Z-24h: {z_24h:.2f})")
        if price_dev_ratio >= 1.5:
            reasons.append(f"Abnormal market price deviation ({price_dev_ratio:.2f}x vs median)")
        if graph_metrics['is_star_hub']:
            reasons.append(f"Mule star-topology transfer to hub receiver (In-Degree: {graph_metrics['receiver_in_degree']})")
        if ml_score >= 0.70:
            reasons.append(f"Isolation Forest multivariate anomaly detected ({ml_score:.2f})")

        if not reasons and should_quarantine:
            reasons.append("Elevated composite fraud risk score")

        return {
            'risk_score': round(composite_risk_score, 4),
            'should_quarantine': should_quarantine,
            'reasons': reasons,
            'metrics': {
                'z_score_1h': round(z_1h, 3),
                'z_score_24h': round(z_24h, 3),
                'price_deviation_ratio': round(price_dev_ratio, 3),
                'out_in_ratio': round(out_in_ratio, 3),
                'receiver_centrality': round(receiver_centrality, 4),
                'ml_anomaly_score': round(ml_score, 4),
                'graph': graph_metrics
            }
        }
