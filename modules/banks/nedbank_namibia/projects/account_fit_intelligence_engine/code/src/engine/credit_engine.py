""" 
Credit Readiness Intelligence Engine — v0.6.0 
 
This engine computes credit readiness KPIs, signals, and scores based on a 
YAML configuration. It leverages the SafeExpressionEvaluator for formula 
execution. 
""" 
 
from typing import Any, Dict, List, Optional 
from engine.kpi_engine import SafeExpressionEvaluator 
 
 
class CreditEngine: 
    """ 
    Config-driven engine for evaluating customer credit readiness. 
 
    Args: 
        credit_config: Loaded credit readiness YAML dict. 
    """ 
 
    def __init__(self, credit_config: Dict[str, Any]) -> None: 
        self._config = credit_config 
        self._thresholds = credit_config.get("thresholds", {}) 
        self._kpis_def = credit_config.get("credit_kpis", {}) 
        self._signals_def = credit_config.get("credit_signals", {}) 
        self._score_def = credit_config.get("score", {}) 
        self._tiers_def = credit_config.get("tiers", {}) 
        self._outputs_def = credit_config.get("outputs", {}) 
        self._evaluator = SafeExpressionEvaluator() 
 
    def compute_credit_kpis(self, features: Dict[str, Any]) -> Dict[str, Any]: 
        """ 
        Evaluate all credit KPI formulas defined in the config. 
        """ 
        namespace = {**features, "thresholds": self._thresholds} 
        results = {} 
 
        for kpi_name, formula in self._kpis_def.items(): 
            try: 
                value = self._evaluator.evaluate(formula, namespace) 
                results[kpi_name] = value 
            except Exception: 
                results[kpi_name] = 0.0 
 
        return results 
 
    def evaluate_signals(self, kpis: Dict[str, Any]) -> List[str]: 
        """ 
        Evaluate credit signals against computed KPIs and thresholds. 
        """ 
        fired = [] 
        namespace = {**kpis, "thresholds": self._thresholds} 
 
        for signal_name, signal_def in self._signals_def.items(): 
            conditions = signal_def.get("all", []) 
            if not conditions: 
                continue 
 
            try: 
                all_true = all( 
                    bool(self._evaluator.evaluate(cond, namespace)) 
                    for cond in conditions 
                ) 
                if all_true: 
                    fired.append(signal_name) 
            except Exception: 
                continue 
 
        return fired 
 
    def compute_credit_score(self, signals: List[str]) -> int: 
        """ 
        Compute credit score (0-100) based on base score and signal penalties. 
        """ 
        base = self._score_def.get("base", 100) 
        penalties = self._score_def.get("penalties", {}) 
        min_score = self._score_def.get("min_score", 0) 
        max_score = self._score_def.get("max_score", 100) 
 
        score = base 
        for sig in signals: 
            score -= penalties.get(sig, 0) 
 
        return max(min_score, min(max_score, int(score))) 
 
    def assign_tier(self, score: int) -> str: 
        """ 
        Assign a readiness tier based on the final score. 
        """ 
        # Sort tiers by min_score descending to find the highest matching tier 
        sorted_tiers = sorted( 
            self._tiers_def.items(), 
            key=lambda x: x[1].get("min_score", 0), 
            reverse=True 
        ) 
 
        for tier_name, tier_def in sorted_tiers: 
            if score >= tier_def.get("min_score", 0): 
                return tier_name 
 
        return "high_risk" 
 
    def generate_credit_insight(self, tier: str, signals: List[str]) -> str: 
        """ 
        Return a human-readable insight template based on tier and signals. 
        """ 
        if tier == "prequalified": 
            return self._outputs_def.get("good_fit", "") 
        elif tier == "near_qualified": 
            return self._outputs_def.get("caution", "") 
        else: 
            return self._outputs_def.get("risk", "") 
 
    def compute_all(self, features: Dict[str, Any]) -> Dict[str, Any]: 
        """ 
        Run the full credit readiness pipeline for a customer. 
        """ 
        kpis = self.compute_credit_kpis(features) 
        signals = self.evaluate_signals(kpis) 
        score = self.compute_credit_score(signals) 
        tier = self.assign_tier(score) 
        insight = self.generate_credit_insight(tier, signals) 
 
        return { 
            "kpis": kpis, 
            "signals": signals, 
            "score": score, 
            "tier": tier, 
            "insight": insight 
        } 
