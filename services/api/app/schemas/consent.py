from pydantic import BaseModel


class ConsentIn(BaseModel):
    purpose: str
