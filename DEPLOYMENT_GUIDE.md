# AWS Solution Estimator - Universal Pricing System Deployment Guide

## Overview

This guide walks you through deploying the enhanced AWS Solution Estimator with the new universal pricing system that combines real AWS pricing data with intelligent cost driver multipliers.

## What's New

### 🆕 **New Components Added**
1. **EventBridge Rule** - Triggers weekly pricing downloads every Sunday at 2 AM UTC
2. **Pricing Download Lambda** - Downloads raw AWS pricing data from AWS Price List API
3. **Pricing Processing Lambda** - Converts raw data to standardized format with 4 usage patterns
4. **Universal Pricing Model** - Handles any AWS service, even ones that don't exist yet

### 🔄 **Enhanced Components**
1. **Pricing Calculator Lambda** - Now uses hybrid approach (real pricing + universal model)
2. **S3 Bucket Structure** - Added `raw-pricing/` and `processed-pricing/` prefixes
3. **IAM Permissions** - Added S3 access for pricing data

## Deployment Steps

### Step 1: Deploy the Updated CloudFormation Template

```bash
# Deploy the updated template with new pricing infrastructure
aws cloudformation deploy \
  --template-file template-two-agents-ssm-fixed.yaml \
  --stack-name aws-solution-estimator \
  --parameter-overrides \
    BucketName=your-website-bucket-name \
    BedrockModelId=anthropic.claude-3-haiku-20240307-v1:0 \
  --capabilities CAPABILITY_IAM \
  --profile shajohs-admin
```

### Step 2: Update the Processing Lambda Function Code

The processing Lambda function code is too large for inline CloudFormation, so we need to update it separately:

```bash
# Make the update script executable
chmod +x update-processing-lambda.py

# Update the processing Lambda with complete code
python3 update-processing-lambda.py aws-solution-estimator shajohs-admin
```

### Step 3: Update the Pricing Calculator Lambda Function

You'll need to replace the existing pricing calculator Lambda code with the new universal pricing model. The new code is in `updated-pricing-calculator-lambda.py`.

**Option A: Update via CloudFormation (Recommended)**
Replace the existing `PricingCalculatorFunction` code in your template with the code from `updated-pricing-calculator-lambda.py` and redeploy.

**Option B: Update via AWS CLI**
```bash
# Create a zip file with the new code
zip pricing-calculator.zip updated-pricing-calculator-lambda.py

# Update the function
aws lambda update-function-code \
  --function-name aws-solution-estimator-pricing-calculator \
  --zip-file fileb://pricing-calculator.zip \
  --profile shajohs-admin
```

### Step 4: Test the System

#### Test 1: Manual Download Trigger
```bash
# Get the download function name
DOWNLOAD_FUNCTION=$(aws cloudformation describe-stack-resources \
  --stack-name aws-solution-estimator \
  --logical-resource-id PricingDownloadFunction \
  --query 'StackResources[0].PhysicalResourceId' \
  --output text \
  --profile shajohs-admin)

# Trigger manual download for testing
aws lambda invoke \
  --function-name $DOWNLOAD_FUNCTION \
  --payload '{}' \
  --profile shajohs-admin \
  download-response.json

echo "Download Response:"
cat download-response.json
```

#### Test 2: Check S3 Bucket Contents
```bash
# Check raw pricing data
aws s3 ls s3://bedrock-artifacts-926942775727/raw-pricing/ --profile shajohs-admin

# Check processed pricing data
aws s3 ls s3://bedrock-artifacts-926942775727/processed-pricing/ --profile shajohs-admin
```

#### Test 3: Test the Pricing Calculator
```bash
# Test with the 3-tier web app example
aws lambda invoke \
  --function-name aws-solution-estimator-pricing-calculator \
  --payload '{
    "user_request": "I want to build a 3 tier web app to test a new website build. I need an EC2 instance for the app layer, another for the presentation layer, a dev RDS instance for my transactions, and S3 bucket for object storage."
  }' \
  --profile shajohs-admin \
  pricing-test-response.json

echo "Pricing Response:"
cat pricing-test-response.json | jq '.'
```

#### Test 4: Test Universal Pricing (Unknown Service)
```bash
# Test with a service not in our download list
aws lambda invoke \
  --function-name aws-solution-estimator-pricing-calculator \
  --payload '{
    "user_request": "I need QuickSight for executive dashboards in my enterprise environment."
  }' \
  --profile shajohs-admin \
  quicksight-test-response.json

echo "QuickSight Response:"
cat quicksight-test-response.json | jq '.'
```

## Expected Results

### After First Successful Download

**S3 Bucket Structure:**
```
bedrock-artifacts-926942775727/
├── raw-pricing/
│   ├── amazonec2-2025-08-05.json      (~500MB)
│   ├── amazonrds-2025-08-05.json      (~200MB)
│   ├── awslambda-2025-08-05.json      (~50MB)
│   ├── amazondynamodb-2025-08-05.json (~30MB)
│   ├── amazons3-2025-08-05.json       (~20MB)
│   ├── amazones-2025-08-05.json       (~50MB)
│   └── amazonsagemaker-2025-08-05.json (~100MB)
└── processed-pricing/
    ├── amazonec2-us-east-1.json       (~2KB)
    ├── amazonrds-us-east-1.json       (~2KB)
    ├── awslambda-us-east-1.json       (~1KB)
    ├── amazondynamodb-us-east-1.json  (~1KB)
    ├── amazons3-us-east-1.json        (~1KB)
    ├── amazones-us-east-1.json        (~1KB)
    └── amazonsagemaker-us-east-1.json (~1KB)
```

### Pricing Calculator Behavior

#### For Known Services (Real Pricing + Usage Patterns)
```json
{
  "service": "Amazon EC2",
  "low": 6.83,
  "high": 8.35,
  "source": "real_pricing_with_usage_patterns",
  "configuration": "t3.micro (1 vCPU, 1GB RAM) - dev usage pattern",
  "description": "Intermittent development usage using real AWS pricing"
}
```

#### For Unknown Services (Universal Pricing Model)
```json
{
  "service": "Amazon QuickSight",
  "low": 127.75,
  "high": 237.25,
  "source": "universal_pricing_model",
  "configuration": "enterprise specialized_analytics workload",
  "description": "Enterprise-grade continuous usage - Advanced analytics and ML services"
}
```

### Sample Complete Response
```json
{
  "solution_type": "3-tier web application for development testing",
  "monthly_low": 25.06,
  "monthly_high": 30.63,
  "services": {
    "Amazon EC2 (App layer server)": {
      "low": 6.83,
      "high": 8.35,
      "source": "real_pricing_with_usage_patterns"
    },
    "Amazon EC2 (Presentation layer server)": {
      "low": 6.83,
      "high": 8.35,
      "source": "real_pricing_with_usage_patterns"
    },
    "Amazon RDS (Transaction database)": {
      "low": 11.17,
      "high": 13.65,
      "source": "real_pricing_with_usage_patterns"
    },
    "Amazon S3 (Object storage)": {
      "low": 0.23,
      "high": 0.28,
      "source": "real_pricing_data"
    }
  },
  "pricing_source": "hybrid_universal_model"
}
```

## Monitoring and Maintenance

### CloudWatch Logs to Monitor
- `/aws/lambda/aws-solution-estimator-pricing-download`
- `/aws/lambda/aws-solution-estimator-pricing-processing`
- `/aws/lambda/aws-solution-estimator-pricing-calculator`

### Weekly Schedule
- **Sundays at 2 AM UTC**: EventBridge triggers download
- **Download duration**: 30-60 minutes
- **Processing duration**: 5-10 minutes
- **Data processed**: ~1GB raw → ~10KB processed

### Key Metrics to Watch
1. **Download success rate**: Should be >90%
2. **Processing success rate**: Should be >95%
3. **S3 storage costs**: ~$25/month for raw data
4. **Lambda execution costs**: ~$5/month for weekly processing

## Troubleshooting

### Common Issues

#### 1. AWS Pricing API Throttling
**Symptoms**: Download Lambda fails with throttling errors
**Solution**: The system has built-in retry logic and will fall back to universal pricing

#### 2. Large File Processing Timeouts
**Symptoms**: Processing Lambda times out
**Solution**: Increase memory to 3008MB or timeout to 15 minutes

#### 3. S3 Access Denied
**Symptoms**: Lambda functions can't read/write S3
**Solution**: Check IAM roles have proper S3 permissions

#### 4. Missing Pricing Data
**Symptoms**: Services return universal pricing instead of real pricing
**Solution**: Check if processed files exist in S3, trigger manual download if needed

### Fallback Behavior
- If real pricing unavailable → Universal pricing model
- If download fails → Previous week's data used
- If processing fails → Universal pricing for affected services
- System never fails completely

## Benefits Achieved

### ✅ **Immediate Benefits**
1. **Realistic Pricing**: No more $10/$50 generic estimates
2. **Context-Aware**: Dev workloads cost less than enterprise
3. **Universal Coverage**: Works for any AWS service
4. **Real Data**: Uses actual AWS pricing when available

### ✅ **Long-term Benefits**
1. **Self-Improving**: Gets more accurate as more services added
2. **Future-Proof**: Works for services that don't exist yet
3. **Scalable**: One model handles infinite services
4. **Maintainable**: Minimal code changes needed for new services

## Next Steps

1. **Week 1**: Monitor first download cycle, verify all services process correctly
2. **Week 2**: Add more services to download list based on user requests
3. **Month 1**: Analyze usage patterns and refine multipliers
4. **Month 2**: Consider expanding to additional regions beyond us-east-1

## Support

If you encounter issues:
1. Check CloudWatch logs for error details
2. Verify S3 bucket permissions and contents
3. Test individual Lambda functions manually
4. Check EventBridge rule is enabled and triggering

The system is designed to be resilient - even if components fail, users will still get reasonable pricing estimates through the universal model.
