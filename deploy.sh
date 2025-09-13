#!/bin/bash
# Media Downloader Service Deployment Script

set -e

echo "🚀 Media Downloader Service Deployment"
echo "======================================"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create downloads directory if it doesn't exist
mkdir -p downloads

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp env.example .env
    echo "✅ .env file created. You can edit it to customize settings."
fi

# Build and start the service
echo "🔨 Building and starting the service..."
docker-compose up -d --build

# Wait for the service to be ready
echo "⏳ Waiting for service to be ready..."
sleep 10

# Check if the service is running
if curl -f http://localhost:8080/health > /dev/null 2>&1; then
    echo "✅ Service is running successfully!"
    echo ""
    echo "🌐 Service URLs:"
    echo "   API: http://localhost:8080"
    echo "   Documentation: http://localhost:8080/docs"
    echo "   Health Check: http://localhost:8080/health"
    echo ""
    echo "📁 Downloaded files will be stored in: ./downloads/"
    echo ""
    echo "🔧 To stop the service: docker-compose down"
    echo "📊 To view logs: docker-compose logs -f"
    echo ""
    echo "🎉 Deployment complete!"
else
    echo "❌ Service failed to start. Check the logs:"
    docker-compose logs
    exit 1
fi
