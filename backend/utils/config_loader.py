"""
Configuration loader for questions and settings.

This module provides utilities to load interview questions and configuration
from JSON files.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

from backend.models.schemas import InterviewQuestion, FactorName


logger = logging.getLogger(__name__)


class ConfigLoader:
    """Load and manage configuration from JSON files."""

    def __init__(self, config_dir: str = "configs"):
        """
        Initialize the config loader.

        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = Path(config_dir)
        self.questions_file = self.config_dir / "questions.json"
        self._config_cache: Optional[Dict[str, Any]] = None

    def load_config(self, force_reload: bool = False) -> Dict[str, Any]:
        """
        Load the complete configuration from questions.json.

        Args:
            force_reload: Force reload from file even if cached

        Returns:
            Complete configuration dictionary
        """
        if self._config_cache and not force_reload:
            return self._config_cache

        try:
            with open(self.questions_file, 'r') as f:
                config = json.load(f)
                self._config_cache = config
                logger.info(f"Loaded configuration from {self.questions_file}")
                return config
        except FileNotFoundError:
            logger.error(f"Configuration file not found: {self.questions_file}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in configuration file: {e}")
            raise

    def get_questions(self) -> List[InterviewQuestion]:
        """
        Load interview questions from configuration.

        Returns:
            List of InterviewQuestion objects
        """
        config = self.load_config()
        questions = []

        for q_data in config.get('questions', []):
            try:
                # Convert factor names from strings to FactorName enum
                factors_targeted = self._parse_factors(q_data.get('active_factors', []))

                question = InterviewQuestion(
                    question_id=f"q{q_data['id']}",
                    question_text=q_data['text'],
                    context=f"Question {q_data['id']} - {q_data.get('tts_emphasis', '')}",
                    factors_targeted=factors_targeted
                )
                questions.append(question)
            except Exception as e:
                logger.error(f"Error parsing question {q_data.get('id')}: {e}")
                continue

        logger.info(f"Loaded {len(questions)} interview questions")
        return questions

    def get_enabled_factors(self) -> List[str]:
        """
        Get list of enabled scoring factors.

        Returns:
            List of factor names that are actively scored
        """
        config = self.load_config()
        return config.get('scoring', {}).get('factors_enabled', [])

    def get_placeholder_factors(self) -> List[str]:
        """
        Get list of placeholder factors.

        Returns:
            List of factor names shown as placeholders
        """
        config = self.load_config()
        return config.get('scoring', {}).get('placeholder_factors', [])

    def show_placeholders(self) -> bool:
        """
        Check if placeholder factors should be shown.

        Returns:
            True if placeholders should be displayed
        """
        config = self.load_config()
        return config.get('scoring', {}).get('show_placeholders', False)

    def get_report_config(self) -> Dict[str, Any]:
        """
        Get report generation configuration.

        Returns:
            Report configuration dictionary
        """
        config = self.load_config()
        return config.get('report', {})

    def get_question_by_id(self, question_id: int) -> Optional[Dict[str, Any]]:
        """
        Get a specific question by its ID.

        Args:
            question_id: Question ID (1-indexed)

        Returns:
            Question data dictionary or None
        """
        config = self.load_config()
        for q in config.get('questions', []):
            if q['id'] == question_id:
                return q
        return None

    def get_question_count(self) -> int:
        """
        Get total number of questions.

        Returns:
            Number of questions in configuration
        """
        config = self.load_config()
        return len(config.get('questions', []))

    def get_expected_duration(self, question_id: int) -> int:
        """
        Get expected duration for a question.

        Args:
            question_id: Question ID (1-indexed)

        Returns:
            Expected duration in seconds
        """
        question = self.get_question_by_id(question_id)
        return question.get('expected_duration', 90) if question else 90

    def get_tts_emphasis(self, question_id: int) -> str:
        """
        Get TTS emphasis text for a question.

        Args:
            question_id: Question ID (1-indexed)

        Returns:
            TTS emphasis text
        """
        question = self.get_question_by_id(question_id)
        return question.get('tts_emphasis', '') if question else ''

    def _parse_factors(self, factor_strings: List[str]) -> List[FactorName]:
        """
        Convert factor name strings to FactorName enum values.

        Args:
            factor_strings: List of factor name strings

        Returns:
            List of FactorName enum values
        """
        factors = []
        factor_map = {
            'AdmitMistake': FactorName.ADMIT_MISTAKE,
            'MindChange': FactorName.MIND_CHANGE,
            'ShareCredit': FactorName.SHARE_CREDIT,
            'LearnerMindset': FactorName.LEARNER_MINDSET,
            'BragFlag': FactorName.BRAG_FLAG,
            'BlameShift': FactorName.BLAME_SHIFT,
            'KnowItAll': FactorName.KNOW_IT_ALL,
            'FeedbackAcceptance': FactorName.FEEDBACK_ACCEPTANCE,
            'SupportGrowth': FactorName.SUPPORT_GROWTH,
            'PraiseHandling': FactorName.PRAISE_HANDLING,
        }

        for factor_str in factor_strings:
            if factor_str in factor_map:
                factors.append(factor_map[factor_str])
            else:
                logger.warning(f"Unknown factor name: {factor_str}")

        return factors


# Global instance for easy access
_config_loader = ConfigLoader()


def get_config_loader() -> ConfigLoader:
    """Get the global config loader instance."""
    return _config_loader


def load_questions() -> List[InterviewQuestion]:
    """
    Convenience function to load questions.

    Returns:
        List of InterviewQuestion objects
    """
    return _config_loader.get_questions()


def get_enabled_factors() -> List[str]:
    """
    Convenience function to get enabled factors.

    Returns:
        List of enabled factor names
    """
    return _config_loader.get_enabled_factors()
