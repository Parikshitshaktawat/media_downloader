#!/bin/bash
# Test script for download.ideaorbit.biz domain setup

echo "🧪 Testing download.ideaorbit.biz domain setup"
echo "=============================================="

# Test local service first
echo "1. Testing local service on port 8080..."
if curl -f http://localhost:8080/health > /dev/null 2>&1; then
    echo "✅ Local service is running on port 8080"
else
    echo "❌ Local service is not running on port 8080"
    echo "   Start the service with: docker-compose up -d"
    exit 1
fi

# Test domain resolution
echo ""
echo "2. Testing domain resolution..."
if nslookup download.ideaorbit.biz > /dev/null 2>&1; then
    echo "✅ Domain resolves correctly"
else
    echo "❌ Domain does not resolve"
    echo "   Make sure DNS is pointing to this server"
    exit 1
fi

# Test HTTP access
echo ""
echo "3. Testing HTTP access..."
if curl -f http://download.ideaorbit.biz/health > /dev/null 2>&1; then
    echo "✅ HTTP access works"
else
    echo "❌ HTTP access failed"
    echo "   Check nginx configuration and reload nginx"
    exit 1
fi

# Test HTTPS access (if SSL is configured)
echo ""
echo "4. Testing HTTPS access..."
if curl -f https://download.ideaorbit.biz/health > /dev/null 2>&1; then
    echo "✅ HTTPS access works"
else
    echo "⚠️  HTTPS access failed (SSL may not be configured yet)"
    echo "   Set up SSL with: sudo certbot --nginx -d download.ideaorbit.biz"
fi

echo ""
echo "🎉 Domain setup test complete!"
echo ""
echo "🌐 Your service is available at:"
echo "   http://download.ideaorbit.biz"
echo "   https://download.ideaorbit.biz (if SSL is configured)"
echo ""
echo "📋 Example usage:"
echo "   curl -X POST https://download.ideaorbit.biz/download \\"
echo "     -H 'Content-Type: application/json' \\"
echo "     -d '{\"url\": \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\"}'"
