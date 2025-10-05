from pydantic import BaseModel


class Message(BaseModel):
    message: str


class ResponseMessage(BaseModel):
    msg: str




