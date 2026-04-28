"""
Rule engine for the Custom WAF.
"""
import re
import logging
from typing import List, Dict, Any, Optional
import yaml
from pathlib import Path

from utils import normalize_string
from config import Config

logger = logging.getLogger(__name__)


class WAFRule:
    """Represents a single WAF rule."""
    
    def __init__(self, rule_dict: Dict[str, Any]):
        """Initialize a rule from dictionary."""
        self.id: str = rule_dict.get("id", "UNKNOWN")
        self.name: str = rule_dict.get("name", "Unknown Rule")
        self.category: str = rule_dict.get("category", "General")
        self.severity: str = rule_dict.get("severity", "Low")
        self.score: int = rule_dict.get("score", 1)
        self.pattern: str = rule_dict.get("pattern", "")
        self.targets: List[str] = rule_dict.get("target", [])
        self.enabled: bool = rule_dict.get("enabled", True)
        self.description: str = rule_dict.get("description", "")
        
        # Compile regex pattern
        self.compiled_pattern: Optional[re.Pattern] = None
        self._compile_pattern()
    
    def _compile_pattern(self) -> None:
        """Compile the regex pattern."""
        if not self.pattern:
            return
        
        try:
            self.compiled_pattern = re.compile(self.pattern, re.IGNORECASE | re.MULTILINE)
        except re.error as e:
            logger.error(f"Failed to compile pattern for rule {self.id}: {e}")
            self.enabled = False
    
    def matches(self, value: str) -> bool:
        """Check if rule matches a value."""
        if not self.enabled or not self.compiled_pattern:
            return False
        
        if not isinstance(value, str):
            value = str(value)
        
        normalized = normalize_string(value)
        return bool(self.compiled_pattern.search(normalized))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert rule to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "severity": self.severity,
            "score": self.score,
            "description": self.description,
        }


class RuleEngine:
    """Engine for loading and evaluating rules."""
    
    def __init__(self, rules_file: str = None):
        """Initialize rule engine."""
        self.rules_file = rules_file or Config.RULES_FILE
        self.rules: List[WAFRule] = []
        self.metrics = {
            "total_rules": 0,
            "enabled_rules": 0,
            "triggered_rules": {},
        }
        self.load_rules()
    
    def load_rules(self) -> None:
        """Load rules from YAML file."""
        try:
            with open(self.rules_file, "r") as f:
                data = yaml.safe_load(f)
            
            if data and "rules" in data:
                for rule_dict in data["rules"]:
                    rule = WAFRule(rule_dict)
                    self.rules.append(rule)
                    self.metrics["total_rules"] += 1
                    if rule.enabled:
                        self.metrics["enabled_rules"] += 1
                    self.metrics["triggered_rules"][rule.id] = 0
            
            logger.info(f"Loaded {len(self.rules)} rules from {self.rules_file}")
        except FileNotFoundError:
            logger.error(f"Rules file not found: {self.rules_file}")
        except yaml.YAMLError as e:
            logger.error(f"Failed to parse rules file: {e}")
        except Exception as e:
            logger.error(f"Error loading rules: {e}")
    
    def evaluate(
        self,
        uri: str = "",
        query_string: str = "",
        headers: Dict[str, str] = None,
        cookies: str = "",
        body: str = "",
    ) -> tuple[int, List[Dict[str, Any]]]:
        """
        Evaluate request against all rules.
        
        Returns:
            Tuple of (total_score, triggered_rules_list)
        """
        headers = headers or {}
        total_score = 0
        triggered_rules = []
        
        for rule in self.rules:
            if not rule.enabled:
                continue
            
            rule_triggered = False
            matched_payload = None
            
            # Check if rule matches any target
            for target in rule.targets:
                target_lower = target.lower()
                
                if target_lower == "uri" and rule.matches(uri):
                    rule_triggered = True
                    matched_payload = uri
                    break
                
                elif target_lower == "query" and rule.matches(query_string):
                    rule_triggered = True
                    matched_payload = query_string
                    break
                
                elif target_lower == "body" and rule.matches(body):
                    rule_triggered = True
                    matched_payload = body
                    break
                
                elif target_lower == "headers":
                    for header_value in headers.values():
                        if rule.matches(str(header_value)):
                            rule_triggered = True
                            matched_payload = str(header_value)
                            break
                    if rule_triggered:
                        break
                
                elif target_lower == "cookies" and rule.matches(cookies):
                    rule_triggered = True
                    matched_payload = cookies
                    break
            
            if rule_triggered:
                total_score += rule.score
                triggered_rules.append({
                    **rule.to_dict(),
                    "matched_payload": matched_payload[:100] if matched_payload else "",
                })
                self.metrics["triggered_rules"][rule.id] += 1
                logger.debug(f"Rule triggered: {rule.id} - {rule.name}")
        
        return total_score, triggered_rules
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get rule engine metrics."""
        return self.metrics.copy()
    
    def disable_rule(self, rule_id: str) -> bool:
        """Disable a rule by ID."""
        for rule in self.rules:
            if rule.id == rule_id:
                rule.enabled = False
                logger.info(f"Disabled rule: {rule_id}")
                return True
        return False
    
    def enable_rule(self, rule_id: str) -> bool:
        """Enable a rule by ID."""
        for rule in self.rules:
            if rule.id == rule_id:
                rule.enabled = True
                logger.info(f"Enabled rule: {rule_id}")
                return True
        return False


# Global rule engine instance
rule_engine = RuleEngine()
