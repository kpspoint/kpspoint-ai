
import base64
import io
import os
import json
import asyncio
import httpx
from datetime import datetime, timezone

from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types
from PIL import Image
from pydantic import BaseModel, EmailStr
import qrcode
import replicate
from supabase import Client, create_client


# CREATE FASTAPI APP
app = FastAPI(title="kpspoint AI API", version="1.0.0")


# CORS CONFIGURATION
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://ai.kpspoint.com",
        "http://localhost:3000",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API KEYS
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
REPLICATE_API_TOKEN = os.getenv("REPLICATE_API_TOKEN")
KIE_API_KEY = os.getenv("KIE_API_KEY")
