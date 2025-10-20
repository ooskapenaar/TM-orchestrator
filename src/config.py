"""
Configuration management for the TasteMatch restaurant data extraction system.
Loads configuration from environment variables and JSON files.
Validates that required paths and resources exist before using them.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from .utils.constants import (
    RESTAURANTS_CONFIG_PATH,
    ONTOLOGY_CONFIG_PATH,
    RESULT_METADATA_TEMPLATE_PATH,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_STATE_DB_PATH,
    DEFAULT_LOG_DIR,
    DEFAULT_LOG_FILE,
    DEFAULT_MAX_CRAWL_DEPTH,
    DEFAULT_PAGE_TIMEOUT_MS,
    DEFAULT_MAX_CONCURRENT_PAGES,
    DEFAULT_MAX_RETRIES,
    DEFAULT_RETRY_DELAY_MS,
    DEFAULT_EXPONENTIAL_BACKOFF,
    DEFAULT_REQUESTS_PER_MINUTE,
    DEFAULT_API_CALLS_PER_MINUTE,
    DEFAULT_MAX_IMAGES_PER_CATEGORY,
    DEFAULT_MIN_IMAGE_WIDTH,
    DEFAULT_MIN_IMAGE_HEIGHT,
    DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD,
    DEFAULT_LOG_LEVEL,
    ERROR_MISSING_API_KEY,
    ERROR_INVALID_CONFIG,
    ERROR_MISSING_CONFIG
)
from .utils.logger import get_logger, log_config

logger = get_logger(__name__)


class Config:
    """
    Configuration container for the orchestrator system.
    Loads and validates all configuration from environment and files.
    """

    def __init__(self, env_file: Optional[Path] = None):
        """
        Initialize configuration.

        Args:
            env_file: Path to .env file (default: .env in project root)
        """
        # Load environment variables
        if env_file is None:
            env_file = Path(__file__).parent.parent / ".env"

        if env_file.exists():
            load_dotenv(env_file)
            logger.info(f"Loaded environment variables from: {env_file}")
        else:
            logger.warning(f"No .env file found at: {env_file}")

        # Load configuration
        self._load_api_config()
        self._load_path_config()
        self._load_scraper_config()
        self._load_retry_config()
        self._load_rate_limit_config()
        self._load_image_config()
        self._load_classification_config()
        self._load_logging_config()

        # Load JSON configurations
        self.restaurants = self._load_restaurants()
        self.ontology = self._load_ontology()
        self.result_template = self._load_result_template()

        # Validate configuration
        self._validate_config()

        # Log configuration for observability
        self._log_all_config()

    def _load_api_config(self) -> None:
        """Load API configuration from environment."""
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.anthropic_api_key:
            raise ValueError(ERROR_MISSING_API_KEY)

    def _load_path_config(self) -> None:
        """Load and validate path configuration."""
        self.output_dir = Path(os.getenv("OUTPUT_DIR", str(DEFAULT_OUTPUT_DIR)))
        self.state_db_path = Path(os.getenv("STATE_DB_PATH", str(DEFAULT_STATE_DB_PATH)))
        self.log_dir = Path(os.getenv("LOG_DIR", str(DEFAULT_LOG_DIR)))
        self.log_file = Path(os.getenv("LOG_FILE", str(DEFAULT_LOG_FILE)))

        # Create directories if they don't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.state_db_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def _load_scraper_config(self) -> None:
        """Load scraper configuration."""
        self.max_crawl_depth = int(os.getenv("MAX_CRAWL_DEPTH", DEFAULT_MAX_CRAWL_DEPTH))
        self.page_timeout_ms = int(os.getenv("PAGE_TIMEOUT_MS", DEFAULT_PAGE_TIMEOUT_MS))
        self.max_concurrent_pages = int(os.getenv("MAX_CONCURRENT_PAGES", DEFAULT_MAX_CONCURRENT_PAGES))

    def _load_retry_config(self) -> None:
        """Load retry configuration."""
        self.max_retries = int(os.getenv("MAX_RETRIES", DEFAULT_MAX_RETRIES))
        self.retry_delay_ms = int(os.getenv("RETRY_DELAY_MS", DEFAULT_RETRY_DELAY_MS))
        self.exponential_backoff = os.getenv("EXPONENTIAL_BACKOFF", str(DEFAULT_EXPONENTIAL_BACKOFF)).lower() == "true"

    def _load_rate_limit_config(self) -> None:
        """Load rate limiting configuration."""
        self.requests_per_minute = int(os.getenv("REQUESTS_PER_MINUTE", DEFAULT_REQUESTS_PER_MINUTE))
        self.api_calls_per_minute = int(os.getenv("API_CALLS_PER_MINUTE", DEFAULT_API_CALLS_PER_MINUTE))

    def _load_image_config(self) -> None:
        """Load image processing configuration."""
        self.max_images_per_category = int(os.getenv("MAX_IMAGES_PER_CATEGORY", DEFAULT_MAX_IMAGES_PER_CATEGORY))
        self.min_image_width = int(os.getenv("MIN_IMAGE_WIDTH", DEFAULT_MIN_IMAGE_WIDTH))
        self.min_image_height = int(os.getenv("MIN_IMAGE_HEIGHT", DEFAULT_MIN_IMAGE_HEIGHT))

    def _load_classification_config(self) -> None:
        """Load classification configuration."""
        self.classification_confidence_threshold = float(
            os.getenv("CLASSIFICATION_CONFIDENCE_THRESHOLD", DEFAULT_CLASSIFICATION_CONFIDENCE_THRESHOLD)
        )

    def _load_logging_config(self) -> None:
        """Load logging configuration."""
        self.log_level = os.getenv("LOG_LEVEL", DEFAULT_LOG_LEVEL)

    def _load_restaurants(self) -> Dict[str, str]:
        """
        Load restaurant configuration from JSON file.

        Returns:
            Dictionary mapping restaurant names to URLs

        Raises:
            FileNotFoundError: If restaurants.json is missing
            ValueError: If JSON is invalid
        """
        if not RESTAURANTS_CONFIG_PATH.exists():
            raise FileNotFoundError(ERROR_MISSING_CONFIG.format(RESTAURANTS_CONFIG_PATH))

        try:
            with open(RESTAURANTS_CONFIG_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
                restaurants = data.get("Restaurants", {})
                logger.info(f"Loaded {len(restaurants)} restaurants from configuration")
                return restaurants
        except json.JSONDecodeError as e:
            raise ValueError(ERROR_INVALID_CONFIG.format(RESTAURANTS_CONFIG_PATH)) from e

    def _load_ontology(self) -> Dict[str, Any]:
        """
        Load ontology configuration from JSON file.

        Returns:
            Dictionary containing cuisine types, appearance categories, etc.

        Raises:
            FileNotFoundError: If ontology.json is missing
            ValueError: If JSON is invalid
        """
        if not ONTOLOGY_CONFIG_PATH.exists():
            raise FileNotFoundError(ERROR_MISSING_CONFIG.format(ONTOLOGY_CONFIG_PATH))

        try:
            with open(ONTOLOGY_CONFIG_PATH, 'r', encoding='utf-8') as f:
                ontology = json.load(f)
                logger.info(f"Loaded ontology with {len(ontology)} categories")
                return ontology
        except json.JSONDecodeError as e:
            raise ValueError(ERROR_INVALID_CONFIG.format(ONTOLOGY_CONFIG_PATH)) from e

    def _load_result_template(self) -> Dict[str, Any]:
        """
        Load result metadata template from JSON file.

        Returns:
            Dictionary containing the result template structure

        Raises:
            FileNotFoundError: If result_metadata.json is missing
            ValueError: If JSON is invalid
        """
        if not RESULT_METADATA_TEMPLATE_PATH.exists():
            raise FileNotFoundError(ERROR_MISSING_CONFIG.format(RESULT_METADATA_TEMPLATE_PATH))

        try:
            with open(RESULT_METADATA_TEMPLATE_PATH, 'r', encoding='utf-8') as f:
                template = json.load(f)
                logger.info("Loaded result metadata template")
                return template
        except json.JSONDecodeError as e:
            raise ValueError(ERROR_INVALID_CONFIG.format(RESULT_METADATA_TEMPLATE_PATH)) from e

    def _validate_config(self) -> None:
        """Validate configuration values."""
        # Validate numeric ranges
        if self.max_crawl_depth < 1:
            raise ValueError("MAX_CRAWL_DEPTH must be >= 1")

        if self.page_timeout_ms < 1000:
            raise ValueError("PAGE_TIMEOUT_MS must be >= 1000")

        if self.max_retries < 0:
            raise ValueError("MAX_RETRIES must be >= 0")

        if self.classification_confidence_threshold < 0 or self.classification_confidence_threshold > 1:
            raise ValueError("CLASSIFICATION_CONFIDENCE_THRESHOLD must be between 0 and 1")

        logger.info("Configuration validation passed")

    def _log_all_config(self) -> None:
        """Log all configuration for observability."""
        config_dict = {
            "ANTHROPIC_API_KEY": self.anthropic_api_key,
            "OUTPUT_DIR": self.output_dir,
            "STATE_DB_PATH": self.state_db_path,
            "MAX_CRAWL_DEPTH": self.max_crawl_depth,
            "PAGE_TIMEOUT_MS": self.page_timeout_ms,
            "MAX_CONCURRENT_PAGES": self.max_concurrent_pages,
            "MAX_RETRIES": self.max_retries,
            "RETRY_DELAY_MS": self.retry_delay_ms,
            "EXPONENTIAL_BACKOFF": self.exponential_backoff,
            "REQUESTS_PER_MINUTE": self.requests_per_minute,
            "API_CALLS_PER_MINUTE": self.api_calls_per_minute,
            "MAX_IMAGES_PER_CATEGORY": self.max_images_per_category,
            "MIN_IMAGE_WIDTH": self.min_image_width,
            "MIN_IMAGE_HEIGHT": self.min_image_height,
            "CLASSIFICATION_CONFIDENCE_THRESHOLD": self.classification_confidence_threshold,
            "LOG_LEVEL": self.log_level,
            "RESTAURANTS_COUNT": len(self.restaurants),
        }
        log_config(logger, config_dict, "Orchestrator Configuration")

    def get_restaurant_output_dir(self, restaurant_name: str) -> Path:
        """
        Get the output directory for a specific restaurant.

        Args:
            restaurant_name: Name of the restaurant

        Returns:
            Path to restaurant's output directory
        """
        # Sanitize restaurant name for filesystem
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in restaurant_name)
        return self.output_dir / safe_name

    def get_restaurant_images_dir(self, restaurant_name: str, category: str) -> Path:
        """
        Get the images directory for a specific restaurant and category.

        Args:
            restaurant_name: Name of the restaurant
            category: Image category (food, interior, exterior)

        Returns:
            Path to category-specific images directory
        """
        return self.get_restaurant_output_dir(restaurant_name) / "images" / category
