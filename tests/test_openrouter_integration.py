"""
Test script to verify OpenRouter integration with gpt-5-nano model.

This script tests:
1. LLM client initialization with OpenRouter
2. API call to OpenRouter with openai/gpt-5-nano model
3. Fallback to OpenAI if OpenRouter fails
4. All agents use correct model configuration
"""

import asyncio
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# Load environment variables with override to get latest values
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path, override=True)

from backend.services.llm.client import LLMClient, ModelName
from backend.core.agents.llm_agent import LLMAgent
from backend.models.schemas import FactorName


async def test_llm_client():
    """Test LLM client with OpenRouter."""
    print("\n" + "="*70)
    print("TEST 1: LLM Client Initialization")
    print("="*70)

    # Check API keys
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")

    print(f"OpenRouter API Key: {'✓ Set' if openrouter_key else '✗ Not set'}")
    print(f"OpenAI API Key: {'✓ Set' if openai_key else '✗ Not set'}")

    if not openrouter_key and not openai_key:
        print("\n❌ ERROR: No API keys found in environment")
        return False

    try:
        # Initialize client with OpenRouter reasoning model
        client = LLMClient(
            model=ModelName.OPENROUTER_GPT5_NANO,
            fallback_model=ModelName.OPENAI_GPT5_NANO
        )

        print(f"\n✓ Client initialized successfully")
        print(f"  Primary Provider: {client.primary_provider}")
        print(f"  Primary Model: {client.model}")
        print(f"  Fallback Model: {client.fallback_model}")
        print(f"  Has Fallback: {client.has_fallback}")

        return True

    except Exception as e:
        print(f"\n❌ Client initialization failed: {e}")
        return False


async def test_api_call():
    """Test actual API call to OpenRouter."""
    print("\n" + "="*70)
    print("TEST 2: API Call to OpenRouter")
    print("="*70)

    try:
        client = LLMClient(
            model=ModelName.OPENROUTER_GPT5_NANO,
            fallback_model=ModelName.OPENAI_GPT5_NANO
        )

        print("\nSending test request to LLM...")

        response = await client.complete(
            system_prompt="You are a helpful assistant.",
            user_prompt="Say 'Hello from OpenRouter!' if you receive this message.",
            max_tokens=50
        )

        print(f"\n✓ API call successful!")
        print(f"  Response: {response}")

        # Check health status
        health = await client.health_check()
        print(f"\n✓ Health check passed")
        print(f"  OpenRouter: {'✓ Available' if health['openrouter_available'] else '✗ Unavailable'}")
        print(f"  OpenAI: {'✓ Available' if health['openai_available'] else '✗ Unavailable'}")

        return True

    except Exception as e:
        print(f"\n❌ API call failed: {e}")
        return False


async def test_agent_configuration():
    """Test that agents use correct model configuration."""
    print("\n" + "="*70)
    print("TEST 3: Agent Model Configuration")
    print("="*70)

    try:
        # Test a sample agent
        agent = LLMAgent(
            agent_id="test_agent",
            factors=[FactorName.ADMIT_MISTAKE]
        )

        print(f"\n✓ Agent initialized successfully")
        print(f"  Agent ID: {agent.agent_id}")
        print(f"  LLM Model: {agent.llm_client.model}")
        print(f"  Fallback Model: {agent.llm_client.fallback_model}")
        print(f"  Expected Primary: openai/gpt-5-nano")
        print(f"  Expected Fallback: gpt-5-nano")

        # Verify correct models
        correct_primary = agent.llm_client.model == "openai/gpt-5-nano"
        correct_fallback = agent.llm_client.fallback_model == "gpt-5-nano"

        if correct_primary and correct_fallback:
            print(f"\n✓ Agent using correct models!")
            return True
        else:
            print(f"\n⚠ Agent using unexpected models")
            if not correct_primary:
                print(f"  Primary model mismatch: {agent.llm_client.model}")
            if not correct_fallback:
                print(f"  Fallback model mismatch: {agent.llm_client.fallback_model}")
            return False

    except Exception as e:
        print(f"\n❌ Agent initialization failed: {e}")
        return False


async def test_all_factor_agents():
    """Test that all factor agents use correct configuration."""
    print("\n" + "="*70)
    print("TEST 4: All Factor Agents Configuration")
    print("="*70)

    # Import all agent classes
    from backend.core.agents.factor_agents.admit_mistake import AdmitMistakeAgent
    from backend.core.agents.factor_agents.mind_change import MindChangeAgent
    from backend.core.agents.factor_agents.share_credit import ShareCreditAgent
    from backend.core.agents.factor_agents.learner_mindset import LearnerMindsetAgent
    from backend.core.agents.factor_agents.brag_flag import BragFlagAgent
    from backend.core.agents.factor_agents.blame_shift import BlameShiftAgent
    from backend.core.agents.factor_agents.know_it_all import KnowItAllAgent
    from backend.core.agents.factor_agents.feedback_acceptance import FeedbackAcceptanceAgent
    from backend.core.agents.factor_agents.support_growth import SupportGrowthAgent
    from backend.core.agents.factor_agents.praise_handling import PraiseHandlingAgent

    agent_classes = [
        ("AdmitMistake", AdmitMistakeAgent),
        ("MindChange", MindChangeAgent),
        ("ShareCredit", ShareCreditAgent),
        ("LearnerMindset", LearnerMindsetAgent),
        ("BragFlag", BragFlagAgent),
        ("BlameShift", BlameShiftAgent),
        ("KnowItAll", KnowItAllAgent),
        ("FeedbackAcceptance", FeedbackAcceptanceAgent),
        ("SupportGrowth", SupportGrowthAgent),
        ("PraiseHandling", PraiseHandlingAgent),
    ]

    all_correct = True

    for name, AgentClass in agent_classes:
        try:
            agent = AgentClass()
            model = agent.llm_client.model
            expected = "openai/gpt-5-nano"

            if model == expected:
                print(f"✓ {name:20s} - Using {model}")
            else:
                print(f"✗ {name:20s} - Using {model} (expected {expected})")
                all_correct = False

        except Exception as e:
            print(f"✗ {name:20s} - Failed to initialize: {e}")
            all_correct = False

    if all_correct:
        print(f"\n✓ All agents configured correctly!")
    else:
        print(f"\n⚠ Some agents have incorrect configuration")

    return all_correct


async def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("OpenRouter Integration Test Suite")
    print("Testing openai/gpt-5-nano model (Reasoning Model)")
    print("="*70)

    results = {}

    # Test 1: Client initialization
    results['client_init'] = await test_llm_client()

    # Test 2: API call (only if client init succeeded)
    if results['client_init']:
        results['api_call'] = await test_api_call()
    else:
        results['api_call'] = False
        print("\n⊘ Skipping API call test (client init failed)")

    # Test 3: Agent configuration
    results['agent_config'] = await test_agent_configuration()

    # Test 4: All factor agents
    results['all_agents'] = await test_all_factor_agents()

    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)

    for test_name, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status:8s} - {test_name}")

    all_passed = all(results.values())

    if all_passed:
        print("\n🎉 All tests passed! OpenRouter integration is working correctly.")
        return 0
    else:
        print("\n⚠ Some tests failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
