# 项目结构

```
QAAI/
├── README.md
├── requirements.txt
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── regulation.py
│   │   │   ├── document.py
│   │   │   └── user.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── document_parser.py
│   │   │   ├── compliance_checker.py
│   │   │   ├── ai_engine.py
│   │   │   └── regulation_service.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── documents.py
│   │   │   ├── regulations.py
│   │   │   └── reports.py
│   │   └── database/
│   │       ├── __init__.py
│   │       ├── connection.py
│   │       └── migrations/
│   ├── tests/
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── utils/
│   ├── public/
│   ├── package.json
│   └── Dockerfile
├── data/
│   ├── regulations/
│   │   ├── hazardous_substances.json
│   │   ├── quality_standards.json
│   │   └── safety_regulations.json
│   └── samples/
│       └── sample_documents/
└── docs/
    ├── api.md
    ├── user_guide.md
    └── deployment.md
```

