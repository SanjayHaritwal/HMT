#!/usr/bin/env python3
"""
Setup Validation Script for AHP Humility Assessment System.

This script validates that all components are properly configured and
can be initialized successfully before running the full system.
"""

import sys
import os
import json
import yaml
from pathlib import Path
from typing import List, Tuple, Optional

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    env_file = project_root / ".env"
    if env_file.exists():
        load_dotenv(env_file)
except ImportError:
    # dotenv not available, env vars must be set manually
    pass


class Colors:
    """ANSI color codes for terminal output."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def print_header(text: str):
    """Print section header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}\n")


def print_check(item: str, status: bool, message: str = ""):
    """Print check result with color coding."""
    symbol = f"{Colors.GREEN}✓{Colors.RESET}" if status else f"{Colors.RED}✗{Colors.RESET}"
    status_text = f"{Colors.GREEN}OK{Colors.RESET}" if status else f"{Colors.RED}FAIL{Colors.RESET}"
    print(f"{symbol} {item:.<60} [{status_text}]")
    if message:
        indent = "  "
        if status:
            print(f"{indent}{Colors.GREEN}{message}{Colors.RESET}")
        else:
            print(f"{indent}{Colors.RED}{message}{Colors.RESET}")


def check_directories() -> Tuple[bool, List[str]]:
    """
    Check that all required directories exist.

    Returns:
        Tuple of (all_exist, missing_directories)
    """
    required_dirs = [
        "backend",
        "backend/api",
        "backend/core",
        "backend/core/agents",
        "backend/core/agents/factor_agents",
        "backend/core/orchestration",
        "backend/services",
        "backend/services/llm",
        "backend/models",
        "prompts",
        "prompts/system",
        "prompts/factors",
        "prompts/factors/admit_mistake",
        "prompts/factors/mind_change",
        "configs",
        "configs/agents",
        "data",
        "data/sessions",
        "data/recordings",
        "data/transcripts",
        "data/reports",
        "scripts",
        "tests",
        "tests/unit",
        "tests/unit/test_agents",
    ]

    missing = []
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if not full_path.exists():
            missing.append(dir_path)

    return len(missing) == 0, missing


def check_prompt_files() -> Tuple[bool, List[str]]:
    """
    Verify all required prompt files exist.

    Returns:
        Tuple of (all_exist, missing_files)
    """
    required_prompts = [
        "prompts/system/humility_scorer.txt",
        "prompts/factors/admit_mistake/system.txt",
        "prompts/factors/admit_mistake/task.txt",
        "prompts/factors/mind_change/system.txt",
        "prompts/factors/mind_change/task.txt",
    ]

    missing = []
    for prompt_path in required_prompts:
        full_path = project_root / prompt_path
        if not full_path.exists():
            missing.append(prompt_path)
        elif full_path.stat().st_size == 0:
            missing.append(f"{prompt_path} (empty file)")

    return len(missing) == 0, missing


def check_config_files() -> Tuple[bool, List[str]]:
    """
    Validate configuration files are valid JSON/YAML.

    Returns:
        Tuple of (all_valid, errors)
    """
    errors = []

    # Check factors.json
    factors_path = project_root / "configs/factors.json"
    if not factors_path.exists():
        errors.append("configs/factors.json not found")
    else:
        try:
            with open(factors_path, 'r') as f:
                data = json.load(f)
                # Validate structure
                if "factors" not in data:
                    errors.append("factors.json missing 'factors' key")
                else:
                    print(f"  → Found {len(data['factors'])} factor definitions")
        except json.JSONDecodeError as e:
            errors.append(f"factors.json invalid JSON: {e}")
        except Exception as e:
            errors.append(f"factors.json error: {e}")

    # Check agent_registry.yaml
    registry_path = project_root / "configs/agents/agent_registry.yaml"
    if not registry_path.exists():
        errors.append("configs/agents/agent_registry.yaml not found")
    else:
        try:
            with open(registry_path, 'r') as f:
                data = yaml.safe_load(f)
                # Validate structure
                if "agents" not in data:
                    errors.append("agent_registry.yaml missing 'agents' key")
                else:
                    enabled_agents = [k for k, v in data['agents'].items() if v.get('enabled', False)]
                    print(f"  → Found {len(enabled_agents)} enabled agents: {enabled_agents}")
        except yaml.YAMLError as e:
            errors.append(f"agent_registry.yaml invalid YAML: {e}")
        except Exception as e:
            errors.append(f"agent_registry.yaml error: {e}")

    return len(errors) == 0, errors


def check_module_imports() -> Tuple[bool, List[str]]:
    """
    Test importing all core modules.

    Returns:
        Tuple of (all_imported, errors)
    """
    errors = []
    modules_to_import = [
        ("backend.models.schemas", "Pydantic models"),
        ("backend.core.agents.base", "Base agent class"),
        ("backend.services.llm.client", "LLM client"),
        ("backend.core.agents.llm_agent", "LLM agent"),
        ("backend.core.agents.factor_agents.admit_mistake", "AdmitMistake agent"),
        ("backend.core.agents.factor_agents.mind_change", "MindChange agent"),
        ("backend.core.orchestration.agent_manager", "Agent manager"),
    ]

    for module_name, description in modules_to_import:
        try:
            __import__(module_name)
            print(f"  → {description}: OK")
        except ImportError as e:
            errors.append(f"{description} ({module_name}): {e}")
        except Exception as e:
            errors.append(f"{description} ({module_name}): {e}")

    return len(errors) == 0, errors


def check_environment_variables() -> Tuple[bool, List[str]]:
    """
    Check environment variables.

    Returns:
        Tuple of (configured, warnings)
    """
    warnings = []

    # Check for .env file
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"

    if not env_file.exists():
        if env_example.exists():
            warnings.append(".env file not found. Copy .env.example to .env and configure it.")
        else:
            warnings.append(".env.example not found")

    # Check critical environment variables
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        warnings.append("OPENROUTER_API_KEY not set (required for LLM calls)")
    elif api_key.startswith("sk-or-v1-your-"):
        warnings.append("OPENROUTER_API_KEY is still set to example value")
    else:
        print(f"  → API key found: {api_key[:15]}...{api_key[-4:]}")

    # Check optional variables
    model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    print(f"  → Model: {model}")

    log_level = os.getenv("LOG_LEVEL", "INFO")
    print(f"  → Log level: {log_level}")

    return len(warnings) == 0, warnings


def check_dependencies() -> Tuple[bool, List[str]]:
    """
    Check if required Python packages are installed.

    Returns:
        Tuple of (all_installed, missing)
    """
    missing = []
    required_packages = [
        "fastapi",
        "pydantic",
        "aiohttp",
        "tenacity",
        "yaml",
        "pytest",
    ]

    for package in required_packages:
        try:
            if package == "yaml":
                __import__("yaml")
            else:
                __import__(package)
            print(f"  → {package}: installed")
        except ImportError:
            missing.append(package)

    return len(missing) == 0, missing


def test_agent_initialization() -> Tuple[bool, str]:
    """
    Attempt to initialize agents.

    Returns:
        Tuple of (success, message)
    """
    try:
        from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent
        from backend.core.agents.factor_agents.mind_change import MindChangeAgent

        # Test AdmitMistake agent
        admit_agent = AdmitMistakeAgent(agent_id="test_admit")
        print(f"  → AdmitMistake agent: {admit_agent.agent_id}")

        # Test MindChange agent
        mind_agent = MindChangeAgent(agent_id="test_mind")
        print(f"  → MindChange agent: {mind_agent.agent_id}")

        # Check prompts loaded
        if not admit_agent.base_system_prompt:
            return False, "AdmitMistake agent prompts not loaded"
        if not mind_agent.base_system_prompt:
            return False, "MindChange agent prompts not loaded"

        print(f"  → Prompts loaded successfully")

        return True, "All agents initialized successfully"

    except Exception as e:
        return False, f"Agent initialization failed: {e}"


def test_agent_manager() -> Tuple[bool, str]:
    """
    Test AgentManager initialization.

    Returns:
        Tuple of (success, message)
    """
    try:
        from backend.core.orchestration.agent_manager import AgentManager

        manager = AgentManager()
        available_factors = manager.get_available_factors()

        if len(available_factors) == 0:
            return False, "No agents available in manager"

        print(f"  → Manager initialized with {len(manager)} agents")
        print(f"  → Available factors: {[f.value for f in available_factors]}")

        return True, f"AgentManager initialized with {len(manager)} agents"

    except Exception as e:
        return False, f"AgentManager initialization failed: {e}"


async def run_minimal_analysis() -> Tuple[bool, str]:
    """
    Run a minimal test analysis.

    Returns:
        Tuple of (success, message)
    """
    try:
        from backend.core.orchestration.agent_manager import AgentManager
        from backend.models.schemas import (
            AnalysisRequest,
            InterviewQuestion,
            TranscriptSegment,
            FactorName
        )

        # Create minimal request
        question = InterviewQuestion(
            question_id="test_q1",
            question_text="Tell me about a mistake.",
            factors_targeted=[FactorName.ADMIT_MISTAKE]
        )

        transcript = [
            TranscriptSegment(
                speaker="interviewer",
                text="Tell me about a mistake.",
                segment_id="seg_001"
            ),
            TranscriptSegment(
                speaker="candidate",
                text="I made a mistake last year. That was my fault. I take responsibility for it.",
                segment_id="seg_002"
            )
        ]

        request = AnalysisRequest(
            session_id="validation_test",
            question=question,
            transcript=transcript,
            factors_to_analyze=[FactorName.ADMIT_MISTAKE]
        )

        # Initialize manager with rule-based only (faster)
        config = {
            "admit_mistake": {
                "llm_weight": 0.0,
                "rule_weight": 1.0,
            }
        }

        manager = AgentManager(config=config)

        # Run analysis
        responses = await manager.analyze(request)

        if not responses:
            return False, "No responses received from agents"

        # Check first response
        response = responses[0]
        if response.error:
            return False, f"Agent returned error: {response.error}"

        if not response.factor_scores:
            return False, "No factor scores returned"

        score = response.factor_scores[0]
        print(f"  → Test analysis score: {score.score:.2f}/10")
        print(f"  → Confidence: {score.confidence:.2f}")
        print(f"  → Evidence spans: {len(score.evidence_spans)}")

        return True, "Minimal test analysis completed successfully"

    except Exception as e:
        return False, f"Test analysis failed: {e}"


def main():
    """Main validation routine."""
    print(f"\n{Colors.BOLD}AHP Humility Assessment System - Setup Validation{Colors.RESET}")
    print(f"Project root: {project_root}\n")

    all_passed = True
    warnings_exist = False

    # 1. Check directories
    print_header("1. Checking Directory Structure")
    dirs_ok, missing_dirs = check_directories()
    print_check("Required directories", dirs_ok,
                f"Missing: {', '.join(missing_dirs)}" if not dirs_ok else f"All {20} directories found")
    all_passed = all_passed and dirs_ok

    # 2. Check prompt files
    print_header("2. Checking Prompt Files")
    prompts_ok, missing_prompts = check_prompt_files()
    print_check("Prompt files", prompts_ok,
                f"Missing: {', '.join(missing_prompts)}" if not prompts_ok else "All 5 prompt files found")
    all_passed = all_passed and prompts_ok

    # 3. Check config files
    print_header("3. Validating Configuration Files")
    configs_ok, config_errors = check_config_files()
    print_check("Configuration files", configs_ok,
                f"Errors: {', '.join(config_errors)}" if not configs_ok else "All configs valid")
    all_passed = all_passed and configs_ok

    # 4. Check dependencies
    print_header("4. Checking Python Dependencies")
    deps_ok, missing_deps = check_dependencies()
    print_check("Required packages", deps_ok,
                f"Missing: {', '.join(missing_deps)}\nRun: pip install -r requirements.txt" if not deps_ok else "All packages installed")
    all_passed = all_passed and deps_ok

    # 5. Test imports
    print_header("5. Testing Module Imports")
    imports_ok, import_errors = check_module_imports()
    print_check("Module imports", imports_ok,
                f"Errors:\n  " + "\n  ".join(import_errors) if not imports_ok else "All modules import successfully")
    all_passed = all_passed and imports_ok

    # 6. Check environment
    print_header("6. Checking Environment Variables")
    env_ok, env_warnings = check_environment_variables()
    print_check("Environment configuration", env_ok,
                f"Warnings:\n  " + "\n  ".join(env_warnings) if not env_ok else "Environment configured")
    if not env_ok:
        warnings_exist = True

    # 7. Test agent initialization
    print_header("7. Testing Agent Initialization")
    if imports_ok and prompts_ok:
        agents_ok, agents_msg = test_agent_initialization()
        print_check("Agent initialization", agents_ok, agents_msg)
        all_passed = all_passed and agents_ok
    else:
        print_check("Agent initialization", False, "Skipped due to previous failures")
        all_passed = False

    # 8. Test AgentManager
    print_header("8. Testing Agent Manager")
    if imports_ok and agents_ok:
        manager_ok, manager_msg = test_agent_manager()
        print_check("AgentManager", manager_ok, manager_msg)
        all_passed = all_passed and manager_ok
    else:
        print_check("AgentManager", False, "Skipped due to previous failures")
        all_passed = False

    # 9. Run minimal test
    print_header("9. Running Minimal Test Analysis")
    if all_passed:
        import asyncio
        test_ok, test_msg = asyncio.run(run_minimal_analysis())
        print_check("Test analysis", test_ok, test_msg)
        all_passed = all_passed and test_ok
    else:
        print_check("Test analysis", False, "Skipped due to previous failures")
        all_passed = False

    # Final summary
    print_header("VALIDATION SUMMARY")

    if all_passed and not warnings_exist:
        print(f"{Colors.GREEN}{Colors.BOLD}✓ Setup validated successfully!{Colors.RESET}")
        print(f"\n{Colors.GREEN}All systems ready. You can now run:{Colors.RESET}")
        print(f"  {Colors.BLUE}• python scripts/run_local.py{Colors.RESET}")
        print(f"  {Colors.BLUE}• pytest tests/unit/test_agents/test_admit_mistake.py -v{Colors.RESET}")
        return 0
    elif all_passed and warnings_exist:
        print(f"{Colors.YELLOW}{Colors.BOLD}⚠ Setup validated with warnings{Colors.RESET}")
        print(f"\n{Colors.YELLOW}System is functional but has warnings. Review above.{Colors.RESET}")
        return 0
    else:
        print(f"{Colors.RED}{Colors.BOLD}✗ Setup validation failed{Colors.RESET}")
        print(f"\n{Colors.RED}Please fix the errors above before proceeding.{Colors.RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
