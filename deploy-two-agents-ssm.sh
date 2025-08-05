#!/bin/bash

# Deploy Two-Agent Architecture with SSM Parameter Store (No Circular Dependencies)
# This fixes the conversation flow issue with proper agent separation

set -e

STACK_NAME="aws-solution-estimator"
REGION="us-east-1"
AWS_PROFILE="shajohs-admin"
EXISTING_BUCKET="aws-solution-estimator-926942775727-1754086697"

echo "🤖🤖 Deploying Two-Agent Architecture with SSM"
echo "=============================================="
echo "Stack: $STACK_NAME"
echo "Bucket: $EXISTING_BUCKET"
echo ""
echo "🧠 This deployment creates:"
echo "   ✅ Agent 1: Conversation Manager (handles greetings, clarifications)"
echo "   ✅ Agent 2: Pricing Specialist (focused on cost analysis)"
echo "   ✅ SSM Parameter Store (stores agent IDs, breaks circular dependency)"
echo "   ✅ Enhanced pricing with Kinesis and OpenSearch support"
echo "   ✅ Proper conversation flow: Hi! → Greeting (no pricing)"
echo ""

# Check Bedrock model access
echo "🔍 Checking Bedrock model access..."
BEDROCK_MODELS=$(aws bedrock list-foundation-models --region $REGION --profile $AWS_PROFILE --query 'modelSummaries[?contains(modelId, `claude-3-haiku`)].modelId' --output text 2>/dev/null || echo "")

if [ -z "$BEDROCK_MODELS" ]; then
    echo "❌ Bedrock Claude 3 Haiku model access not detected."
    echo "   Please enable Bedrock model access: AWS Console > Bedrock > Model access"
    exit 1
else
    echo "✅ Bedrock model access confirmed"
fi

# Check current stack status
echo ""
echo "📊 Checking current stack status..."
CURRENT_STATUS=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --region $REGION \
    --profile $AWS_PROFILE \
    --query 'Stacks[0].StackStatus' \
    --output text)

echo "Current status: $CURRENT_STATUS"

if [[ "$CURRENT_STATUS" != "CREATE_COMPLETE" && "$CURRENT_STATUS" != "UPDATE_COMPLETE" && "$CURRENT_STATUS" != "UPDATE_ROLLBACK_COMPLETE" ]]; then
    echo "❌ Stack is not ready for updates. Status: $CURRENT_STATUS"
    exit 1
fi

echo ""
echo "🏗️ Deploying SSM-based two-agent architecture..."

# Deploy with the SSM-based template using S3 (FIXED VERSION)
aws cloudformation deploy \
    --template-file template-two-agents-ssm-fixed.yaml \
    --stack-name $STACK_NAME \
    --parameter-overrides BucketName=$EXISTING_BUCKET \
    --capabilities CAPABILITY_IAM \
    --region $REGION \
    --profile $AWS_PROFILE \
    --s3-bucket $EXISTING_BUCKET \
    --no-fail-on-empty-changeset

if [ $? -eq 0 ]; then
    echo "✅ CloudFormation deployment completed successfully"
    
    # Get outputs
    echo ""
    echo "📊 Stack outputs:"
    
    WEBSITE_URL=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Stacks[0].Outputs[?OutputKey==`WebsiteURL`].OutputValue' \
        --output text)
    
    API_ENDPOINT=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
        --output text)
    
    CONVERSATION_AGENT_ID=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Stacks[0].Outputs[?OutputKey==`ConversationManagerAgentId`].OutputValue' \
        --output text)
    
    PRICING_AGENT_ID=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Stacks[0].Outputs[?OutputKey==`PricingSpecialistAgentId`].OutputValue' \
        --output text)
    
    CLOUDFRONT_ID=$(aws cloudformation describe-stacks \
        --stack-name $STACK_NAME \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontDistributionId`].OutputValue' \
        --output text)
    
    echo "Website URL: $WEBSITE_URL"
    echo "API Endpoint: $API_ENDPOINT"
    echo "Conversation Manager Agent ID: $CONVERSATION_AGENT_ID"
    echo "Pricing Specialist Agent ID: $PRICING_AGENT_ID"
    echo "CloudFront Distribution ID: $CLOUDFRONT_ID"
    
    # Verify SSM parameters were created
    echo ""
    echo "🔧 Verifying SSM parameters..."
    
    CONV_SSM_VALUE=$(aws ssm get-parameter \
        --name "/solution-estimator/$STACK_NAME/conversation-manager-agent-id" \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Parameter.Value' \
        --output text 2>/dev/null || echo "")
    
    PRICING_SSM_VALUE=$(aws ssm get-parameter \
        --name "/solution-estimator/$STACK_NAME/pricing-specialist-agent-id" \
        --region $REGION \
        --profile $AWS_PROFILE \
        --query 'Parameter.Value' \
        --output text 2>/dev/null || echo "")
    
    if [ "$CONV_SSM_VALUE" = "$CONVERSATION_AGENT_ID" ]; then
        echo "✅ Conversation Manager Agent ID stored in SSM"
    else
        echo "⚠️  Warning: SSM parameter mismatch for Conversation Manager"
    fi
    
    if [ "$PRICING_SSM_VALUE" = "$PRICING_AGENT_ID" ]; then
        echo "✅ Pricing Specialist Agent ID stored in SSM"
    else
        echo "⚠️  Warning: SSM parameter mismatch for Pricing Specialist"
    fi
    
    # Prepare both Bedrock Agents
    echo ""
    echo "🤖 Preparing Bedrock Agents..."
    
    # Prepare Conversation Manager Agent
    if [ ! -z "$CONVERSATION_AGENT_ID" ] && [ "$CONVERSATION_AGENT_ID" != "None" ]; then
        echo "Preparing Conversation Manager Agent..."
        aws bedrock-agent prepare-agent \
            --agent-id $CONVERSATION_AGENT_ID \
            --region $REGION \
            --profile $AWS_PROFILE > /dev/null 2>&1
        
        if [ $? -eq 0 ]; then
            echo "✅ Conversation Manager Agent prepared"
        else
            echo "⚠️  Warning: Could not prepare Conversation Manager Agent"
        fi
    fi
    
    # Prepare Pricing Specialist Agent
    if [ ! -z "$PRICING_AGENT_ID" ] && [ "$PRICING_AGENT_ID" != "None" ]; then
        echo "Preparing Pricing Specialist Agent..."
        aws bedrock-agent prepare-agent \
            --agent-id $PRICING_AGENT_ID \
            --region $REGION \
            --profile $AWS_PROFILE > /dev/null 2>&1
        
        if [ $? -eq 0 ]; then
            echo "✅ Pricing Specialist Agent prepared"
        else
            echo "⚠️  Warning: Could not prepare Pricing Specialist Agent"
        fi
    fi
    
    # Wait for preparation to complete
    echo "⏳ Waiting for agent preparation to complete..."
    sleep 30
    
    # Create aliases for both agents
    if [ ! -z "$CONVERSATION_AGENT_ID" ] && [ "$CONVERSATION_AGENT_ID" != "None" ]; then
        CONV_ALIAS_RESPONSE=$(aws bedrock-agent create-agent-alias \
            --agent-id $CONVERSATION_AGENT_ID \
            --agent-alias-name "LIVE" \
            --description "Live conversation manager" \
            --region $REGION \
            --profile $AWS_PROFILE 2>/dev/null || echo "")
        
        if [ ! -z "$CONV_ALIAS_RESPONSE" ]; then
            echo "✅ Conversation Manager alias created"
        fi
    fi
    
    if [ ! -z "$PRICING_AGENT_ID" ] && [ "$PRICING_AGENT_ID" != "None" ]; then
        PRICING_ALIAS_RESPONSE=$(aws bedrock-agent create-agent-alias \
            --agent-id $PRICING_AGENT_ID \
            --agent-alias-name "LIVE" \
            --description "Live pricing specialist" \
            --region $REGION \
            --profile $AWS_PROFILE 2>/dev/null || echo "")
        
        if [ ! -z "$PRICING_ALIAS_RESPONSE" ]; then
            echo "✅ Pricing Specialist alias created"
        fi
    fi
    
    # Test the SSM-based two-agent conversation flow
    echo ""
    echo "🧪 Testing SSM-based two-agent conversation flow..."
    
    echo "=== Test 1: Greeting (Should NOT trigger pricing) ==="
    API_TEST1=$(curl -s -X POST $API_ENDPOINT/estimate \
        -H "Content-Type: application/json" \
        -d '{"message": "Hi!"}' \
        -w "%{http_code}")
    
    HTTP_CODE1="${API_TEST1: -3}"
    RESPONSE_BODY1="${API_TEST1%???}"
    
    if [ "$HTTP_CODE1" = "200" ]; then
        echo "✅ Greeting test successful (HTTP $HTTP_CODE1)"
        INTENT1=$(echo $RESPONSE_BODY1 | jq -r '.intent // "unknown"' 2>/dev/null || echo "unknown")
        echo "   Intent detected: $INTENT1"
        
        if [[ "$INTENT1" == "greeting" ]]; then
            echo "🎉 SUCCESS: Greeting properly handled by Conversation Manager!"
        else
            echo "⚠️  Warning: Intent not detected as greeting"
        fi
    else
        echo "⚠️  Greeting test failed (HTTP $HTTP_CODE1)"
    fi
    
    echo ""
    echo "=== Test 2: Vague Request (Should ask clarifying questions) ==="
    API_TEST2=$(curl -s -X POST $API_ENDPOINT/estimate \
        -H "Content-Type: application/json" \
        -d '{"message": "I want to build a web app"}' \
        -w "%{http_code}")
    
    HTTP_CODE2="${API_TEST2: -3}"
    RESPONSE_BODY2="${API_TEST2%???}"
    
    if [ "$HTTP_CODE2" = "200" ]; then
        echo "✅ Vague request test successful (HTTP $HTTP_CODE2)"
        INTENT2=$(echo $RESPONSE_BODY2 | jq -r '.intent // "unknown"' 2>/dev/null || echo "unknown")
        echo "   Intent detected: $INTENT2"
    else
        echo "⚠️  Vague request test failed (HTTP $HTTP_CODE2)"
    fi
    
    echo ""
    echo "=== Test 3: Specific Request with OpenSearch (Should get pricing) ==="
    API_TEST3=$(curl -s -X POST $API_ENDPOINT/estimate \
        -H "Content-Type: application/json" \
        -d '{"message": "I need to create an analytics pipeline for streaming data. The solution needs to process data in real-time, and the data needs to be ingested into Amazon OpenSearch."}' \
        -w "%{http_code}")
    
    HTTP_CODE3="${API_TEST3: -3}"
    RESPONSE_BODY3="${API_TEST3%???}"
    
    if [ "$HTTP_CODE3" = "200" ]; then
        echo "✅ Specific request test successful (HTTP $HTTP_CODE3)"
        INTENT3=$(echo $RESPONSE_BODY3 | jq -r '.intent // "unknown"' 2>/dev/null || echo "unknown")
        echo "   Intent detected: $INTENT3"
        
        if [[ "$INTENT3" == "specific_request" ]]; then
            echo "🎉 SUCCESS: Specific request properly routed to Pricing Specialist!"
        fi
    else
        echo "⚠️  Specific request test failed (HTTP $HTTP_CODE3)"
    fi
    
    echo ""
    echo "🎉 SSM-based Two-Agent Architecture deployment completed!"
    echo "======================================================"
    echo "🌐 Website URL: $WEBSITE_URL"
    echo "🔗 API Endpoint: $API_ENDPOINT"
    echo "🤖 Conversation Manager: $CONVERSATION_AGENT_ID"
    echo "💰 Pricing Specialist: $PRICING_AGENT_ID"
    echo "📡 CloudFront Distribution: $CLOUDFRONT_ID"
    echo ""
    echo "🚀 SSM-Based Architecture Features:"
    echo "   ✅ No circular dependencies (agents read IDs from SSM)"
    echo "   ✅ Conversation Manager handles greetings naturally"
    echo "   ✅ Asks clarifying questions for vague requests"
    echo "   ✅ Routes specific requests to Pricing Specialist"
    echo "   ✅ Enhanced pricing with Kinesis and OpenSearch support"
    echo "   ✅ Professional conversation flow"
    echo ""
    echo "🧪 Test the enhanced conversation:"
    echo "   • 'Hi!' → Should get friendly greeting (no pricing)"
    echo "   • 'I want to build a web app' → Should ask clarifying questions"
    echo "   • 'I need an analytics pipeline with OpenSearch' → Should get pricing"
    echo ""
    echo "🔧 Architecture Benefits:"
    echo "   • Reliable greeting handling (no accidental pricing)"
    echo "   • Clean separation of concerns with SSM parameter store"
    echo "   • No circular dependencies in CloudFormation"
    echo "   • Easier to debug and maintain"
    
else
    echo "❌ CloudFormation deployment failed"
    echo "   Check CloudFormation console for details"
    exit 1
fi
