# Stage 1: Build the frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# Stage 2: Build the backend and combine
FROM python:3.10-slim AS runner
WORKDIR /app

# Install system dependencies needed for basic operations
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy backend requirements and install
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Copy backend source code
COPY backend ./backend

# Copy built frontend assets from Stage 1
COPY --from=frontend-builder /app/dist ./dist

# Set working directory to backend folder
WORKDIR /app/backend

# Expose the application port
EXPOSE 8000

# Set Python encoding environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONUTF8=1

# Command to run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
