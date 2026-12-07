from typing import Literal
from pydantic import BaseModel, Field, field_validator

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2400)

class AskRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1200)
    mode: Literal["list", "summarize", "generate"] = "generate"
    history: list[Message] = Field(default_factory=list, max_length=8)
    previous_ids: list[str] = Field(default_factory=list, max_length=8)

    @field_validator("query")
    @classmethod
    def nonempty(cls, value):
        if not value.strip():
            raise ValueError("Query cannot be blank")
        return value.strip()

class DemoRequest(BaseModel):
    kind: Literal["consultation","support","application","partner"]
    topic: str = Field(min_length=1,max_length=100)
    scenario: str = Field(min_length=1,max_length=600)

class NLQuery(BaseModel):
    text: str = Field(min_length=1,max_length=1200)
    @field_validator("text")
    @classmethod
    def nonempty(cls,value):
        if not value.strip():
            raise ValueError("Query cannot be blank")
        return value.strip()

class NLContext(BaseModel):
    prev: list[str] = Field(default_factory=list,max_length=8)

class NLPrefer(BaseModel):
    mode: Literal["list","summarize","list, summarize","list,summarize"] = "summarize"
    streaming: Literal[False] = False
    response_format: Literal["conversational_search"] = "conversational_search"

class NLAskRequest(BaseModel):
    """A non-streaming conversational_search subset of NLWeb v0.55."""
    query: NLQuery
    context: NLContext = Field(default_factory=NLContext)
    prefer: NLPrefer = Field(default_factory=NLPrefer)
