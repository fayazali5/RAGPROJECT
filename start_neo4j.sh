#!/bin/bash

# Start Neo4j using Docker Compose
echo "🚀 Starting Neo4j..."
docker-compose up -d

echo ""
echo "⏳ Waiting for Neo4j to start (this may take 30-60 seconds)..."
sleep 30

echo ""
echo "✅ Neo4j should now be running!"
echo ""
echo "📊 Access Neo4j Browser at: http://localhost:7474"
echo "   Username: neo4j"
echo "   Password: password"
echo ""
echo "🔧 Connection details for app:"
echo "   URI: bolt://localhost:7687"
echo "   User: neo4j"
echo "   Password: password"
echo ""
echo "📝 To check status: docker-compose ps"
echo "📝 To stop: docker-compose down"
echo "📝 To view logs: docker-compose logs -f neo4j"
