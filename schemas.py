from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class CalendarEvents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    category_id: Optional[Union[int, float]]=None
    event_title: str
    event_description: Optional[str]=None
    event_location: Optional[str]=None
    start_dt: Any
    end_dt: Any
    is_all_day: Optional[Union[int, float]]=None
    recurrence_rule: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadCalendarEvents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    category_id: Optional[Union[int, float]]=None
    event_title: str
    event_description: Optional[str]=None
    event_location: Optional[str]=None
    start_dt: Any
    end_dt: Any
    is_all_day: Optional[Union[int, float]]=None
    recurrence_rule: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class EventCategories(BaseModel):
    user_id: Optional[Union[int, float]]=None
    category_name: str
    color_hex: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadEventCategories(BaseModel):
    user_id: Optional[Union[int, float]]=None
    category_name: str
    color_hex: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class EventReminders(BaseModel):
    event_id: Optional[Union[int, float]]=None
    notify_before_minutes: int
    notification_type: str
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadEventReminders(BaseModel):
    event_id: Optional[Union[int, float]]=None
    notify_before_minutes: int
    notification_type: str
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    timezone: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    timezone: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    timezone: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    timezone: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEventReminders(BaseModel):
    event_id: Optional[Union[int, float]]=None
    notify_before_minutes: Union[int, float] = Field(...)
    notification_type: str = Field(..., max_length=50)
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostEventCategories(BaseModel):
    user_id: Optional[Union[int, float]]=None
    category_name: str = Field(..., max_length=50)
    color_hex: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEventCategoriesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    category_name: str = Field(..., max_length=50)
    color_hex: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutEventRemindersId(BaseModel):
    id: str = Field(..., max_length=100)
    event_id: Optional[Union[int, float]]=None
    notify_before_minutes: Union[int, float] = Field(...)
    notification_type: str = Field(..., max_length=50)
    is_sent: Optional[Union[int, float]]=None
    sent_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCalendarEvents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    category_id: Optional[Union[int, float]]=None
    event_title: str = Field(..., max_length=255)
    event_description: Optional[str]=None
    event_location: Optional[str]=None
    start_dt: str = Field(..., max_length=100)
    end_dt: str = Field(..., max_length=100)
    is_all_day: Optional[Union[int, float]]=None
    recurrence_rule: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCalendarEventsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    category_id: Optional[Union[int, float]]=None
    event_title: str = Field(..., max_length=255)
    event_description: Optional[str]=None
    event_location: Optional[str]=None
    start_dt: str = Field(..., max_length=100)
    end_dt: str = Field(..., max_length=100)
    is_all_day: Optional[Union[int, float]]=None
    recurrence_rule: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEventRemindersIdQueryParams(BaseModel):
    """Query parameter validation for get_event_reminders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetEventCategoriesIdQueryParams(BaseModel):
    """Query parameter validation for get_event_categories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEventCategoriesIdQueryParams(BaseModel):
    """Query parameter validation for delete_event_categories_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteEventRemindersIdQueryParams(BaseModel):
    """Query parameter validation for delete_event_reminders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCalendarEventsIdQueryParams(BaseModel):
    """Query parameter validation for get_calendar_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCalendarEventsIdQueryParams(BaseModel):
    """Query parameter validation for delete_calendar_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
