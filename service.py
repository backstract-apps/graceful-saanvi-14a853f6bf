from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    display_name: str = raw_data.display_name
    avatar_url: str = raw_data.avatar_url
    timezone: str = raw_data.timezone
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "timezone": timezone,
        "avatar_url": avatar_url,
        "display_name": display_name,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    display_name: str = raw_data.display_name
    avatar_url: str = raw_data.avatar_url
    timezone: str = raw_data.timezone
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "timezone": timezone,
            "avatar_url": avatar_url,
            "display_name": display_name,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def get_event_reminders(
    request: Request,
    db: Session,
):

    query = db.query(models.EventReminders)

    event_reminders_all = query.all()
    event_reminders_all = (
        [new_data.to_dict() for new_data in event_reminders_all]
        if event_reminders_all
        else event_reminders_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_reminders_all": event_reminders_all},
    }
    return res


async def get_event_reminders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EventReminders)
    query = query.filter(and_(models.EventReminders.id == id))

    event_reminders_one = query.first()

    event_reminders_one = (
        (
            event_reminders_one.to_dict()
            if hasattr(event_reminders_one, "to_dict")
            else vars(event_reminders_one)
        )
        if event_reminders_one
        else event_reminders_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_reminders_one": event_reminders_one},
    }
    return res


async def post_event_reminders(
    request: Request,
    db: Session,
    raw_data: schemas.PostEventReminders,
):
    event_id: Union[int, float] = raw_data.event_id
    notify_before_minutes: Union[int, float] = raw_data.notify_before_minutes
    notification_type: str = raw_data.notification_type
    is_sent: Union[int, float] = raw_data.is_sent
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "is_sent": is_sent,
        "event_id": event_id,
        "sent_at_dt": sent_at_dt,
        "created_at_dt": created_at_dt,
        "notification_type": notification_type,
        "notify_before_minutes": notify_before_minutes,
    }
    new_event_reminders = models.EventReminders(**record_to_be_added)
    db.add(new_event_reminders)
    db.commit()
    db.refresh(new_event_reminders)
    event_reminders_inserted_record = new_event_reminders.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_reminders_inserted_record": event_reminders_inserted_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaGl2YW0xMTExQG1heXNvbi5kZXYiLCAidXNlcl9pZCI6ICJlMjQ0ZWViZWVkMDU0ZWNhYmRhYjgwZjBiMjJkNmM1NCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJlMjQ0ZWViZWVkMDU0ZWNhYmRhYjgwZjBiMjJkNmM1NCIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4Mzk1MTcxMiwgImV4cGlyeV90aW1lIjogMTc4Mzk1MTcxMn0Kz-uh75YP1opR7P18VBPau7uy7OPrum5VEDmmPsRQ_WgOra6vZ5ICRdlXG79YIKP9h_ACO_vONN_f_ihYxpEL",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_ca8d8bacd4494850bee5158e0107bac0",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_event_categories(
    request: Request,
    db: Session,
):

    query = db.query(models.EventCategories)

    event_categories_all = query.all()
    event_categories_all = (
        [new_data.to_dict() for new_data in event_categories_all]
        if event_categories_all
        else event_categories_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_categories_all": event_categories_all},
    }
    return res


async def get_event_categories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EventCategories)
    query = query.filter(and_(models.EventCategories.id == id))

    event_categories_one = query.first()

    event_categories_one = (
        (
            event_categories_one.to_dict()
            if hasattr(event_categories_one, "to_dict")
            else vars(event_categories_one)
        )
        if event_categories_one
        else event_categories_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_categories_one": event_categories_one},
    }
    return res


async def post_event_categories(
    request: Request,
    db: Session,
    raw_data: schemas.PostEventCategories,
):
    user_id: Union[int, float] = raw_data.user_id
    category_name: str = raw_data.category_name
    color_hex: str = raw_data.color_hex
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "color_hex": color_hex,
        "category_name": category_name,
        "created_at_dt": created_at_dt,
    }
    new_event_categories = models.EventCategories(**record_to_be_added)
    db.add(new_event_categories)
    db.commit()
    db.refresh(new_event_categories)
    event_categories_inserted_record = new_event_categories.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_categories_inserted_record": event_categories_inserted_record},
    }
    return res


async def put_event_categories_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEventCategoriesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    category_name: str = raw_data.category_name
    color_hex: str = raw_data.color_hex
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.EventCategories)
    query = query.filter(and_(models.EventCategories.id == id))
    event_categories_edited_record = query.first()

    if event_categories_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "color_hex": color_hex,
            "category_name": category_name,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(event_categories_edited_record, key, value)

        db.commit()

        db.refresh(event_categories_edited_record)

        event_categories_edited_record = (
            event_categories_edited_record.to_dict()
            if hasattr(event_categories_edited_record, "to_dict")
            else vars(event_categories_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_categories_edited_record": event_categories_edited_record},
    }
    return res


async def delete_event_categories_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EventCategories)
    query = query.filter(and_(models.EventCategories.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        event_categories_deleted = record_to_delete.to_dict()
    else:
        event_categories_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_categories_deleted": event_categories_deleted},
    }
    return res


async def put_event_reminders_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutEventRemindersId,
):
    id: str = raw_data.id
    event_id: Union[int, float] = raw_data.event_id
    notify_before_minutes: Union[int, float] = raw_data.notify_before_minutes
    notification_type: str = raw_data.notification_type
    is_sent: Union[int, float] = raw_data.is_sent
    sent_at_dt: str = convert_to_datetime(raw_data.sent_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.EventReminders)
    query = query.filter(and_(models.EventReminders.id == id))
    event_reminders_edited_record = query.first()

    if event_reminders_edited_record:
        for key, value in {
            "id": id,
            "is_sent": is_sent,
            "event_id": event_id,
            "sent_at_dt": sent_at_dt,
            "created_at_dt": created_at_dt,
            "notification_type": notification_type,
            "notify_before_minutes": notify_before_minutes,
        }.items():
            setattr(event_reminders_edited_record, key, value)

        db.commit()

        db.refresh(event_reminders_edited_record)

        event_reminders_edited_record = (
            event_reminders_edited_record.to_dict()
            if hasattr(event_reminders_edited_record, "to_dict")
            else vars(event_reminders_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_reminders_edited_record": event_reminders_edited_record},
    }
    return res


async def delete_event_reminders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.EventReminders)
    query = query.filter(and_(models.EventReminders.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        event_reminders_deleted = record_to_delete.to_dict()
    else:
        event_reminders_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"event_reminders_deleted": event_reminders_deleted},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def get_calendar_events(
    request: Request,
    db: Session,
):

    query = db.query(models.CalendarEvents)

    calendar_events_all = query.all()
    calendar_events_all = (
        [new_data.to_dict() for new_data in calendar_events_all]
        if calendar_events_all
        else calendar_events_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_all": calendar_events_all},
    }
    return res


async def get_calendar_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CalendarEvents)
    query = query.filter(and_(models.CalendarEvents.id == id))

    calendar_events_one = query.first()

    calendar_events_one = (
        (
            calendar_events_one.to_dict()
            if hasattr(calendar_events_one, "to_dict")
            else vars(calendar_events_one)
        )
        if calendar_events_one
        else calendar_events_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_one": calendar_events_one},
    }
    return res


async def post_calendar_events(
    request: Request,
    db: Session,
    raw_data: schemas.PostCalendarEvents,
):
    user_id: Union[int, float] = raw_data.user_id
    category_id: Union[int, float] = raw_data.category_id
    event_title: str = raw_data.event_title
    event_description: str = raw_data.event_description
    event_location: str = raw_data.event_location
    start_dt: str = convert_to_datetime(raw_data.start_dt)
    end_dt: str = convert_to_datetime(raw_data.end_dt)
    is_all_day: Union[int, float] = raw_data.is_all_day
    recurrence_rule: str = raw_data.recurrence_rule
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "end_dt": end_dt,
        "user_id": user_id,
        "start_dt": start_dt,
        "is_all_day": is_all_day,
        "category_id": category_id,
        "event_title": event_title,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "event_location": event_location,
        "recurrence_rule": recurrence_rule,
        "event_description": event_description,
    }
    new_calendar_events = models.CalendarEvents(**record_to_be_added)
    db.add(new_calendar_events)
    db.commit()
    db.refresh(new_calendar_events)
    calendar_events_inserted_record = new_calendar_events.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_inserted_record": calendar_events_inserted_record},
    }
    return res


async def put_calendar_events_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCalendarEventsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    category_id: Union[int, float] = raw_data.category_id
    event_title: str = raw_data.event_title
    event_description: str = raw_data.event_description
    event_location: str = raw_data.event_location
    start_dt: str = convert_to_datetime(raw_data.start_dt)
    end_dt: str = convert_to_datetime(raw_data.end_dt)
    is_all_day: Union[int, float] = raw_data.is_all_day
    recurrence_rule: str = raw_data.recurrence_rule
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.CalendarEvents)
    query = query.filter(and_(models.CalendarEvents.id == id))
    calendar_events_edited_record = query.first()

    if calendar_events_edited_record:
        for key, value in {
            "id": id,
            "end_dt": end_dt,
            "user_id": user_id,
            "start_dt": start_dt,
            "is_all_day": is_all_day,
            "category_id": category_id,
            "event_title": event_title,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "event_location": event_location,
            "recurrence_rule": recurrence_rule,
            "event_description": event_description,
        }.items():
            setattr(calendar_events_edited_record, key, value)

        db.commit()

        db.refresh(calendar_events_edited_record)

        calendar_events_edited_record = (
            calendar_events_edited_record.to_dict()
            if hasattr(calendar_events_edited_record, "to_dict")
            else vars(calendar_events_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_edited_record": calendar_events_edited_record},
    }
    return res


async def delete_calendar_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CalendarEvents)
    query = query.filter(and_(models.CalendarEvents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        calendar_events_deleted = record_to_delete.to_dict()
    else:
        calendar_events_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_deleted": calendar_events_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """UYdPUOeSXSwa4PEkhyqZt3pRZpiZ7hMnLifye1xSDJk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """UYdPUOeSXSwa4PEkhyqZt3pRZpiZ7hMnLifye1xSDJk=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """UYdPUOeSXSwa4PEkhyqZt3pRZpiZ7hMnLifye1xSDJk="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
