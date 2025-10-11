#!/bin/bash
# Test script for Smart Crop Detection API

BASE_URL="http://localhost:5000"

echo "======================================"
echo "Testing Smart Crop Detection API"
echo "======================================"
echo ""

# Test 1: Health Check
echo "1️⃣  Testing Health Check..."
curl -s $BASE_URL/health | python3 -m json.tool
echo ""

# Test 2: Get All Fields
echo "2️⃣  Getting All Fields..."
curl -s $BASE_URL/api/v1/fields | python3 -m json.tool | head -20
echo ""

# Test 3: Get Specific Field
echo "3️⃣  Getting Field #1..."
curl -s $BASE_URL/api/v1/fields/1 | python3 -m json.tool
echo ""

# Test 4: Create New Field
echo "4️⃣  Creating New Field..."
curl -s -X POST $BASE_URL/api/v1/fields \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Field",
    "location": {"lat": 37.8, "lon": -122.5},
    "area_hectares": 15.0,
    "crop_type": "rice",
    "owner": "Test Farmer"
  }' | python3 -m json.tool
echo ""

# Test 5: Get Metrics
echo "5️⃣  Getting System Metrics..."
curl -s $BASE_URL/api/v1/metrics | python3 -m json.tool
echo ""

# Test 6: Get Analyses
echo "6️⃣  Getting Analyses..."
curl -s $BASE_URL/api/v1/analysis | python3 -m json.tool
echo ""

# Test 7: Get Active Alerts
echo "7️⃣  Getting Active Alerts..."
curl -s $BASE_URL/api/v1/alerts/active | python3 -m json.tool
echo ""

echo "======================================"
echo "✅ All API tests completed!"
echo "======================================"
