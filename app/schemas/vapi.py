from typing import List, Any, Dict, Optional
from pydantic import BaseModel, ConfigDict

class ToolCallFunction(BaseModel):
    name: str
    arguments: Dict[str, Any]

class ToolCall(BaseModel):
    id: str
    type: str = "function"
    function: ToolCallFunction

class VapiToolCall(BaseModel):
    """Flattened tool call structure used in toolCallList"""
    id: str
    type: str = "function"
    function: Optional[ToolCallFunction] = None
    name: Optional[str] = None
    arguments: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(extra='allow')

class VapiMessage(BaseModel):
    toolCalls: List[ToolCall] = []
    toolCallList: List[VapiToolCall] = []

class VapiRequest(BaseModel):
    message: VapiMessage
