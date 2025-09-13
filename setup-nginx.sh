#!/bin/bash
# Setup nginx configuration for download.ideaorbit.biz

set -e

echo "🔧 Setting up nginx configuration for download.ideaorbit.biz"
echo "=========================================================="

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Please run this script as root (use sudo)"
    exit 1
fi

# Check if nginx is installed
if ! command -v nginx &> /dev/null; then
    echo "❌ Nginx is not installed. Please install nginx first."
    exit 1
fi

# Copy nginx configuration
echo "📝 Copying nginx configuration..."
cp nginx-download.conf /etc/nginx/sites-available/download.ideaorbit.biz

# Create symbolic link to enable the site
echo "🔗 Enabling the site..."
ln -sf /etc/nginx/sites-available/download.ideaorbit.biz /etc/nginx/sites-enabled/

# Test nginx configuration
echo "🧪 Testing nginx configuration..."
if nginx -t; then
    echo "✅ Nginx configuration is valid"
else
    echo "❌ Nginx configuration test failed"
    exit 1
fi

# Reload nginx
echo "🔄 Reloading nginx..."
systemctl reload nginx

echo ""
echo "✅ Nginx configuration setup complete!"
echo ""
echo "🌐 Your media downloader service will be available at:"
echo "   http://download.ideaorbit.biz"
echo "   https://download.ideaorbit.biz (after SSL setup)"
echo ""
echo "📋 Next steps:"
echo "1. Make sure your media downloader service is running on port 8080"
echo "2. Test the service: curl http://download.ideaorbit.biz/health"
echo "3. Set up SSL certificate with Let's Encrypt:"
echo "   sudo certbot --nginx -d download.ideaorbit.biz"
echo ""
echo "🔧 To remove this configuration:"
echo "   sudo rm /etc/nginx/sites-enabled/download.ideaorbit.biz"
echo "   sudo rm /etc/nginx/sites-available/download.ideaorbit.biz"
echo "   sudo systemctl reload nginx"
