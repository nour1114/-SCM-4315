from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


class InstanceType(str, Enum):
    STANDARD = "standard"
    PREMIUM = "premium"


class AllocationCreate(BaseModel):
    resource_id: str = Field(
        ...,
        pattern=r"^4315-R[1-3]$",
        description="Valid resource ID"
    )

    instance_type: InstanceType

    instance_count: int = Field(
        ...,
        ge=1,
        le=2,
        description="Maximum 2 instances per allocation"
    )


class AllocationUpdate(BaseModel):
    resource_id: str = Field(
        ...,
        pattern=r"^4315-R[1-3]$"
    )

    instance_type: InstanceType

    instance_count: int = Field(
        ...,
        ge=1,
        le=2
    )


class AllocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    allocation_id: str
    resource_id: str
    instance_type: InstanceType
    instance_count: int
    credits_reserved: int
    status: str