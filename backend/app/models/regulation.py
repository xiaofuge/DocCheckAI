"""
法规模型
"""

from sqlalchemy import Column, String, DateTime, Text
from datetime import datetime
from ..database.connection import Base

class Regulation(Base):
    __tablename__ = "regulations"
    
    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False)
    content = Column(Text)
    source = Column(String)
    effective_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
