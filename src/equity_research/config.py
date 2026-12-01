"""Validated application settings and Dahl client creation."""

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr, model_validator


class Settings(BaseModel):
    sec_identity: str
    dahl_api_key: SecretStr = SecretStr("")
    llm_model: str = "deepseek-ai/DeepSeek-V4-Flash-0731"
    llm_base_url: str = "https://inference.dahl.global/v1"
    llm_timeout: float = Field(45, gt=0)
    data_dir: Path = Path("data")
    cache_ttl_hours: float = Field(6, gt=0)
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_device: Literal["auto", "cpu", "cuda"] = "auto"
    embedding_batch_size: int = Field(32, ge=1)
    chunk_max_characters: int = Field(1500, ge=100)
    chunk_new_after: int = Field(1200, ge=50)
    chunk_overlap: int = Field(100, ge=0)
    retrieval_top_k: int = Field(8, ge=1, le=30)
    max_agent_retries: int = Field(2, ge=0, le=5)
    max_concurrent_companies: int = Field(3, ge=1, le=8)

    @model_validator(mode="after")
    def validate_chunk_sizes(self):
        if not self.chunk_overlap < self.chunk_new_after <= self.chunk_max_characters:
            raise ValueError("Chunk sizes must satisfy overlap < new_after <= max_characters.")
        return self

    @classmethod
    def load(cls):
        from dotenv import load_dotenv

        load_dotenv()
        return cls.model_validate({key: os.environ[key.upper()] for key in cls.model_fields if key.upper() in os.environ})

    def model_client(self):
        from langchain_openai import ChatOpenAI

        if not self.dahl_api_key.get_secret_value():
            raise ValueError("Set DAHL_API_KEY to enable narrative synthesis and natural-language planning.")
        return ChatOpenAI(model=self.llm_model, api_key=self.dahl_api_key,
                          base_url=self.llm_base_url, timeout=self.llm_timeout, max_retries=1)
