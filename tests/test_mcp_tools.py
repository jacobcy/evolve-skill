# tests/test_mcp_tools.py
import pytest
import json
from unittest.mock import Mock, AsyncMock
from core.mcp_tools import TriggerEvolutionTool, GetHealthStatusTool, GetAncestryTool


@pytest.mark.asyncio
async def test_trigger_evolution_tool_metadata():
    tool = TriggerEvolutionTool()
    assert tool.name() == "trigger_evolution"
    assert "evolution" in tool.description().lower()

    schema = tool.input_schema()
    assert schema["type"] == "object"
    assert "force" in schema["properties"]
    assert schema["properties"]["force"]["type"] == "boolean"


@pytest.mark.asyncio
async def test_trigger_evolution_tool_execute():
    mock_monitor = Mock()
    mock_monitor.trigger = AsyncMock(return_value=True)

    tool = TriggerEvolutionTool(mock_monitor)
    result = await tool.execute(force=True)

    assert "success" in result
    assert result["success"] == True


@pytest.mark.asyncio
async def test_trigger_evolution_tool_sets_force_event():
    import asyncio
    force_event = asyncio.Event()
    tool = TriggerEvolutionTool(force_event=force_event)
    result = await tool.execute(force=True)
    
    assert force_event.is_set() is True
    assert result["success"] == True


@pytest.mark.asyncio
async def test_get_health_status_tool_metadata():
    tool = GetHealthStatusTool()
    assert tool.name() == "get_health_status"
    assert "health" in tool.description().lower()


@pytest.mark.asyncio
async def test_get_health_status_tool_execute():
    mock_monitor = Mock()
    mock_monitor.get_status = Mock(return_value={
        "health_score": 0.8,
        "status": "healthy"
    })

    tool = GetHealthStatusTool(mock_monitor)
    result = await tool.execute()

    assert "health_score" in result
    assert result["health_score"] == 0.8


@pytest.mark.asyncio
async def test_get_ancestry_tool_metadata():
    tool = GetAncestryTool()
    assert tool.name() == "get_ancestry"
    assert "ancestry" in tool.description().lower()


@pytest.mark.asyncio
async def test_get_ancestry_tool_execute():
    mock_data = [
        {"generation": 1, "image": "openclaw:v1"},
        {"generation": 2, "image": "openclaw:v2"}
    ]

    tool = GetAncestryTool(ancestry_file=None)
    tool._load_ancestry = Mock(return_value=mock_data)

    result = await tool.execute()

    assert "ancestry" in result
    assert result["ancestry"] == mock_data
