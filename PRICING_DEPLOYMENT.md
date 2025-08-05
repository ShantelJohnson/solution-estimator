# AWS Solution Estimator - New Pricing System Deployment

This document outlines the deployment of the new universal pricing system that combines real AWS pricing data with intelligent cost driver multipliers.

## Architecture Overview

```
EventBridge (weekly) → Download Lambda → S3 (raw-pricing/) → Processing Lambda → S3 (processed-pricing/)
                                                                                           ↑
User Request → Bedrock Agent → Updated Pricing Calculator Lambda (hybrid pricing)
```

## Deployment Steps

### 1. Deploy EventBridge Rule and Download Lambda

```bash
# Deploy the EventBridge rule and download Lambda
aws cloudformation deploy \
  --template-file pricing-eventbridge-rule.yaml \
  --stack-name solution-estimator-pricing-download \
  --capabilities CAPABILITY_IAM \
  --profile shajohs-admin
```

### 2. Deploy Processing Lambda

```bash
# Deploy the processing Lambda function
aws cloudformation deploy \
  --template-file pricing-processing-template.yaml \
  --stack-name solution-estimator-pricing-processing \
  --capabilities CAPABILITY_IAM \
  --profile shajohs-admin
```

### 3. Update the Main Solution Estimator Stack

Replace the existing pricing calculator Lambda function code in your main CloudFormation template with the new universal pricing model code from `updated-pricing-calculator-lambda.py`.

Key changes needed in `template-two-agents-ssm-fixed.yaml`:

1. **Update the Lambda function code** in the `PricingCalculatorFunction` resource
2. **Add S3 permissions** for the bedrock-artifacts bucket:

```yaml
# Add to the PricingLambdaExecutionRole policies
- PolicyName: S3PricingDataAccess
  PolicyDocument:
    Version: '2012-10-17'
    Statement:
      - Effect: Allow
        Action:
          - s3:GetObject
          - s3:ListBucket
        Resource:
          - 'arn:aws:s3:::bedrock-artifacts-926942775727'
          - 'arn:aws:s3:::bedrock-artifacts-926942775727/processed-pricing/*'
```

### 4. Test the System

#### Manual Test of Download Function
```bash
# Trigger the download function manually for testing
aws lambda invoke \
  --function-name solution-estimator-pricing-download-PricingDownloadFunction-XXXXX \
  --payload '{}' \
  --profile shajohs-admin \
  response.json

cat response.json
```

#### Test the Processing Function
```bash
# Test processing with sample data
aws lambda invoke \
  --function-name solution-estimator-pricing-processing-PricingProcessingFunction-XXXXX \
  --payload '{
    "downloaded_services": [
      {
        "service": "AmazonEC2",
        "s3_key": "raw-pricing/amazonec2-2025-08-05.json",
        "size_mb": 500
      }
    ]
  }' \
  --profile shajohs-admin \
  processing-response.json

cat processing-response.json
```

#### Test the Updated Pricing Calculator
```bash
# Test the pricing calculator with the 3-tier web app example
aws lambda invoke \
  --function-name aws-solution-estimator-pricing-calculator \
  --payload '{
    "user_request": "I want to build a 3 tier web app to test a new website build. I need an EC2 instance for the app layer, another for the presentation layer, a dev RDS instance for my transactions, and S3 bucket for object storage."
  }' \
  --profile shajohs-admin \
  pricing-response.json

cat pricing-response.json
```

## Expected Results

### After First Download (Week 1)
- S3 bucket will contain raw pricing files in `raw-pricing/` prefix
- Processed pricing files will be created in `processed-pricing/` prefix
- Services with real pricing data: EC2, RDS, Lambda, DynamoDB, S3, OpenSearch, SageMaker

### Pricing Calculator Behavior

#### For Known Services (e.g., EC2)
```json
{
  "service": "Amazon EC2",
  "low": 6.83,
  "high": 8.35,
  "source": "real_pricing_with_usage_patterns",
  "configuration": "t3.micro (1 vCPU, 1GB RAM) - dev usage pattern"
}
```

#### For Unknown Services (e.g., QuickSight)
```json
{
  "service": "Amazon QuickSight", 
  "low": 12.78,
  "high": 23.73,
  "source": "universal_pricing_model",
  "configuration": "dev specialized_analytics workload"
}
```

## Monitoring and Maintenance

### CloudWatch Logs
Monitor these log groups:
- `/aws/lambda/solution-estimator-pricing-download-PricingDownloadFunction-XXXXX`
- `/aws/lambda/solution-estimator-pricing-processing-PricingProcessingFunction-XXXXX`
- `/aws/lambda/aws-solution-estimator-pricing-calculator`

### S3 Bucket Structure
```
bedrock-artifacts-926942775727/
├── raw-pricing/
│   ├── amazonec2-2025-08-05.json      (~500MB)
│   ├── amazonrds-2025-08-05.json      (~200MB)
│   └── awslambda-2025-08-05.json      (~50MB)
└── processed-pricing/
    ├── amazonec2-us-east-1.json       (~2KB)
    ├── amazonrds-us-east-1.json       (~2KB)
    └── awslambda-us-east-1.json       (~1KB)
```

### Weekly Schedule
- **Sundays at 2 AM UTC**: EventBridge triggers download
- **Download duration**: ~30-60 minutes (depending on AWS API performance)
- **Processing duration**: ~5-10 minutes
- **Total data processed**: ~1GB raw → ~20KB processed

## Troubleshooting

### Common Issues

1. **AWS Pricing API Throttling**
   - The download Lambda has retry logic and timeouts
   - If downloads fail, the system falls back to universal pricing

2. **Large File Processing**
   - Processing Lambda has 2GB memory and 15-minute timeout
   - Files are processed one at a time to avoid memory issues

3. **S3 Access Issues**
   - Ensure IAM roles have proper S3 permissions
   - Check bucket policy allows Lambda access

### Fallback Behavior
- If real pricing data is unavailable, the system automatically uses universal pricing
- Users see clear indicators of pricing source in responses
- No service requests fail due to missing pricing data

## Benefits of New System

1. **Real AWS Pricing**: Uses actual AWS pricing data when available
2. **Universal Coverage**: Works for any AWS service, even new ones
3. **Context-Aware**: Pricing reflects actual usage patterns (dev vs enterprise)
4. **Self-Improving**: Automatically gets more accurate as more services are added
5. **Reliable**: Graceful fallbacks ensure system always works

## Next Steps

1. **Monitor first week** of operation to ensure downloads work correctly
2. **Add more services** to download list based on user requests
3. **Refine multipliers** based on real usage data
4. **Consider regional expansion** beyond us-east-1
