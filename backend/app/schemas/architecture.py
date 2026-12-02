"""Public contract for reviewed architecture documentation, not runtime telemetry."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SourceReference(BaseModel):
    label: str
    path: str = Field(description="Repository-relative source path")


class ArchitectureDecision(BaseModel):
    id: str
    title: str
    decision: str
    reason: str
    pros: list[str]
    cons: list[str]
    alternatives: list[str] = Field(
        default_factory=list,
        description="Possible alternatives, not a claim they were evaluated",
    )
    status: Literal["implemented", "planned", "evaluating"]
    references: list[SourceReference] = Field(min_length=1)


class DecisionSection(BaseModel):
    id: str
    title: str
    decisions: list[ArchitectureDecision] = Field(min_length=1)


class Technology(BaseModel):
    name: str
    purpose: str
    references: list[SourceReference] = Field(min_length=1)


class TechnologyGroup(BaseModel):
    id: str
    title: str
    items: list[Technology]


class DatasetAttribution(BaseModel):
    name: str
    maintainer: str
    url: str
    citation_url: str
    acknowledgement: str
    references: list[SourceReference]


class WorkflowNode(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    label: str
    x: int = Field(ge=0)
    y: int = Field(ge=0)


class WorkflowEdge(BaseModel):
    source: str
    target: str
    label: str = ""


class ArchitectureWorkflow(BaseModel):
    id: str
    title: str
    description: str
    image_url: str = Field(description="API-origin-relative SVG URL")
    alt_text: str
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]
    references: list[SourceReference]

    @model_validator(mode="after")
    def validate_graph(self):
        ids = [node.id for node in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("Workflow node IDs must be unique")
        if any(e.source not in ids or e.target not in ids for e in self.edges):
            raise ValueError("Workflow edges must reference existing nodes")
        return self


class ArchitectureResponse(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    content_version: str
    reviewed_on: date
    kind: Literal["reviewed_documentation"] = "reviewed_documentation"
    title: str
    summary: str
    limitations: list[str]
    dataset: DatasetAttribution
    sections: list[DecisionSection]
    technology_stack: list[TechnologyGroup]
    workflow: ArchitectureWorkflow
    references: list[SourceReference]

    @model_validator(mode="after")
    def validate_ids(self):
        for ids in (
            [s.id for s in self.sections],
            [d.id for s in self.sections for d in s.decisions],
            [g.id for g in self.technology_stack],
        ):
            if len(ids) != len(set(ids)):
                raise ValueError("Section, decision, and technology group IDs must be unique")
        return self
