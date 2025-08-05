# AWS Solution Estimator - Two-Agent Architecture

A sophisticated AWS pricing calculator that uses a two-agent conversational AI architecture to provide intelligent cost estimates and architectural guidance.

## 🌐 **Live Demo**

**Web Interface**: [https://dqghvhlva7slb.cloudfront.net](https://dqghvhlva7slb.cloudfront.net)

## 🏗️ Architecture Overview

This solution implements a **two-agent architecture** using Amazon Bedrock Agents:

### **Conversation Manager Agent**
- Handles greetings and general inquiries
- Classifies user intent (greeting, vague request, specific request)
- Routes specific pricing requests to the Pricing Specialist Agent
- Asks clarifying questions for vague requests

### **Pricing Specialist Agent**
- Analyzes detailed solution requirements
- Provides comprehensive cost breakdowns
- Offers architectural recommendations
- Suggests cost optimizations

### **Key Components**
- **Amazon Bedrock Agents**: Two specialized AI agents with distinct roles
- **AWS Lambda**: Serverless functions for conversation orchestration and pricing calculations
- **API Gateway**: RESTful API for web interface integration
- **SSM Parameter Store**: Enables secure agent-to-agent communication
- **CloudFront + S3**: Static web hosting with global CDN
- **DynamoDB**: Session storage and metadata (optional)

## 🚀 Quick Start

### Prerequisites

1. AWS CLI installed and configured with appropriate permissions
2. Access to Amazon Bedrock (Claude 3 Haiku model enabled)
3. Permissions for CloudFormation, Lambda, API Gateway, Bedrock, and SSM

### Step 1: Deploy the Infrastructure

```bash
# Make the deployment script executable
chmod +x deploy-two-agents-ssm.sh

# Run the deployment
./deploy-two-agents-ssm.sh
```

The script will:
- Deploy the CloudFormation stack with two-agent architecture
- Create and prepare both Bedrock Agents
- Set up SSM parameters for agent communication
- Deploy web interface to S3 with CloudFront CDN
- Display the API endpoint and web interface URL

### Step 2: Test the Solution

**Option 1: Use the Web Interface**
- Visit the CloudFront URL provided in the deployment output
- Start chatting with the AI assistant

**Option 2: Test via API**
```bash
curl -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "Hi!"}'
```

## 🧪 Testing Examples

The solution handles three types of interactions:

### **1. Greetings** ✅
```
User: "Hi!"
Response: Friendly greeting with capability overview (no pricing calculation)
Intent: greeting
```

### **2. Vague Requests** ✅
```
User: "I want to build a web app"
Response: Clarifying questions to gather requirements
Intent: vague_request
```

### **3. Specific Requests** ✅
```
User: "I need an analytics pipeline for streaming data with OpenSearch"
Response: Detailed pricing analysis with cost breakdown
Intent: specific_request
```

## 📁 Repository Structure

```
solution-estimator/
├── template-two-agents-ssm-fixed.yaml  # CloudFormation template
├── deploy-two-agents-ssm.sh           # Deployment script
├── index.html                         # Web interface
├── styles.css                         # Web interface styles
├── script.js                          # Web interface JavaScript (updated for two-agent API)
├── README.md                          # This file
├── DEPLOYMENT_SUCCESS.md              # Success summary
├── TROUBLESHOOTING.md                 # Comprehensive troubleshooting guide
└── cleanup.sh                         # Cleanup script
```

## 🔧 Architecture Benefits

- **Intelligent Routing**: Only calls pricing agent when needed
- **Natural Conversations**: Proper greeting handling and clarifying questions
- **Separation of Concerns**: Each agent has a specific role
- **Scalable Design**: Easy to add more specialized agents
- **Cost Effective**: Optimized Bedrock usage
- **Global Availability**: CloudFront CDN for fast worldwide access

## 💰 Cost Considerations

Estimated monthly costs for moderate usage:

- **Lambda**: ~$5-15 (based on invocations)
- **API Gateway**: ~$3-10 (based on requests)
- **Bedrock Agents**: ~$10-50 (based on conversations)
- **SSM Parameter Store**: ~$1-2 (parameter storage)
- **CloudFront**: ~$1-5 (data transfer and requests)
- **S3**: ~$1-2 (storage and requests)
- **CloudWatch**: ~$2-5 (logs and monitoring)

**Total estimated cost: $25-90/month**

## 🔒 Security Features

- IAM roles with least privilege access
- SSM Parameter Store for secure agent communication
- API Gateway with CORS configuration
- CloudFront with HTTPS enforcement
- No hardcoded credentials or sensitive data

## 🧹 Cleanup

To remove all resources and avoid ongoing charges:

```bash
./cleanup.sh
```

This will delete the CloudFormation stack and all associated resources.

## 🎯 Key Features

✅ **Smart Intent Classification**: Distinguishes between greetings, vague requests, and specific requirements  
✅ **Two-Agent Architecture**: Specialized agents for conversation management and pricing analysis  
✅ **Real-time Pricing**: Uses AWS Pricing API for accurate cost estimates  
✅ **Architectural Guidance**: Provides service recommendations and optimization suggestions  
✅ **Web Interface**: Clean, responsive UI with global CDN delivery  
✅ **Serverless Design**: Fully serverless architecture for cost efficiency  
✅ **Error Resilience**: Robust error handling with automatic retry logic  

## 🔧 Troubleshooting

If you encounter issues with the web interface:

1. **Check the API directly**: Test with curl commands (see examples above)
2. **Wait for CloudFront**: Cache invalidation takes 5-15 minutes
3. **Review logs**: Check CloudWatch logs for detailed error information
4. **Consult the guide**: See `TROUBLESHOOTING.md` for comprehensive debugging steps

## 📞 Support

This is a production-ready solution demonstrating advanced conversational AI architecture patterns with AWS services.

For questions or improvements, refer to the AWS documentation for:
- [Amazon Bedrock Agents](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- [AWS Lambda](https://docs.aws.amazon.com/lambda/)
- [Amazon API Gateway](https://docs.aws.amazon.com/apigateway/)
- [AWS Systems Manager Parameter Store](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html)
- [Amazon CloudFront](https://docs.aws.amazon.com/cloudfront/)

## 📄 License

This solution is provided as-is for educational and demonstration purposes. Modify as needed for your use case.
