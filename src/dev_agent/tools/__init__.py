from dev_agent.tools.base import Tool, ToolRegistry
from dev_agent.tools.bash import BashTool
from dev_agent.tools.file_edit import FileEditTool
from dev_agent.tools.file_read import FileReadTool
from dev_agent.tools.file_write import FileWriteTool
from dev_agent.tools.grep import GrepTool
from dev_agent.tools.list_dir import ListDirTool
from dev_agent.tools.planning import PlanningTool


def create_default_registry(workdir: str) -> ToolRegistry:
    """Create a registry with all built-in tools."""
    registry = ToolRegistry()
    registry.register(FileReadTool(workdir))
    registry.register(FileEditTool(workdir))
    registry.register(FileWriteTool(workdir))
    registry.register(BashTool(workdir))
    registry.register(GrepTool(workdir))
    registry.register(ListDirTool(workdir))
    registry.register(PlanningTool())
    return registry
