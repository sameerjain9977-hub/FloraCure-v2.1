from datetime import datetime
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, ConfigDict

ActivityType = Literal["watering", "fertilizing", "pruning", "repotting", "other"]


class HerbSummary(BaseModel):
    id: int
    common_name: str
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    default_image: Optional[str] = None
    is_model_supported: bool = True

    model_config = ConfigDict(from_attributes=True)


class PlantCareLogCreate(BaseModel):
    activity_type: ActivityType
    activity_date: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=1000)


class PlantCareLogResponse(BaseModel):
    id: str
    plant_id: str
    user_id: str
    activity_type: str
    activity_date: datetime
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PlantCareLogListResponse(BaseModel):
    items: List[PlantCareLogResponse]
    total: int


class PlantCareScheduleCreate(BaseModel):
    activity_type: ActivityType
    frequency_days: Optional[int] = Field(None, ge=1, le=365, description="Interval in days; null for one-off")
    next_due_date: datetime
    notes: Optional[str] = Field(None, max_length=500)


class PlantCareScheduleUpdate(BaseModel):
    activity_type: Optional[ActivityType] = None
    frequency_days: Optional[int] = Field(None, ge=1, le=365)
    next_due_date: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class PlantCareScheduleResponse(BaseModel):
    id: str
    plant_id: str
    user_id: str
    activity_type: str
    frequency_days: Optional[int] = None
    next_due_date: datetime
    notes: Optional[str] = None
    is_active: bool
    last_completed_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScheduleCompleteRequest(BaseModel):
    notes: Optional[str] = Field(None, max_length=1000, description="Notes to record in generated care log")
    log_activity: bool = Field(True, description="Whether to automatically append a care log entry")


class GardenPlantCreate(BaseModel):
    herb_id: int
    nickname: Optional[str] = Field(None, max_length=100)
    quantity: int = Field(1, ge=1, le=1000)
    location: Optional[str] = Field(None, max_length=100)
    date_planted: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=2000)


class GardenPlantUpdate(BaseModel):
    nickname: Optional[str] = Field(None, max_length=100)
    quantity: Optional[int] = Field(None, ge=1, le=1000)
    location: Optional[str] = Field(None, max_length=100)
    date_planted: Optional[datetime] = None
    notes: Optional[str] = Field(None, max_length=2000)


class GardenPlantResponse(BaseModel):
    id: str
    user_id: str
    herb_id: int
    nickname: Optional[str] = None
    quantity: int = 1
    location: Optional[str] = None
    date_planted: Optional[datetime] = None
    notes: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    herb: Optional[HerbSummary] = None
    active_schedules_count: int = 0
    next_due_task: Optional[str] = None
    next_due_date: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class GardenPlantDetailResponse(BaseModel):
    id: str
    user_id: str
    herb_id: int
    nickname: Optional[str] = None
    quantity: int = 1
    location: Optional[str] = None
    date_planted: Optional[datetime] = None
    notes: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    herb: Optional[HerbSummary] = None
    care_logs: List[PlantCareLogResponse] = []
    care_schedules: List[PlantCareScheduleResponse] = []

    model_config = ConfigDict(from_attributes=True)


class GardenPlantListResponse(BaseModel):
    items: List[GardenPlantResponse]
    total: int
    page: int
    page_size: int


class CareReminderResponse(BaseModel):
    schedule_id: str
    plant_id: str
    plant_nickname: Optional[str] = None
    herb_common_name: str
    plant_image: Optional[str] = None
    activity_type: str
    next_due_date: datetime
    frequency_days: Optional[int] = None
    is_overdue: bool
    days_until_due: int
    notes: Optional[str] = None


class GardenStatsResponse(BaseModel):
    total_plants: int
    total_species: int
    overdue_tasks_count: int
    upcoming_tasks_count: int
    care_logs_this_month: int
