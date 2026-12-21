#! /bin/bash

uv run python manage.py migrate
uv run python manage.py runserver 8002
