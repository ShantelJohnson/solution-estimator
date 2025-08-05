# 🔧 Troubleshooting Guide

## Common Issues and Solutions

### 1. "I received your request but encountered an unexpected response format"

**Cause**: This error typically occurs when:
- The pricing specialist agent returns a malformed response
- Network timeout during agent-to-agent communication
- Temporary Bedrock Agent service unavailability

**Solutions**:
✅ **Automatic Retry**: The system now includes automatic retry logic (3 attempts)  
✅ **Improved Error Handling**: Better validation of agent responses  
✅ **Graceful Degradation**: Fallback to helpful error messages  

**If the issue persists**:
1. Wait 30-60 seconds and try again
2. Try rephrasing your request with more specific details
3. Check CloudWatch logs for detailed error information

### 2. Empty or No Response

**Symptoms**: The API returns empty response or times out

**Solutions**:
```bash
# Check if the API Gateway is accessible
curl -s https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate

# Test with a simple greeting
curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "Hi!"}'
```

### 3. Lambda Function Errors

**Check CloudWatch Logs**:
```bash
# View conversation orchestrator logs
aws logs describe-log-streams \
  --log-group-name "/aws/lambda/aws-solution-estimator-conversation-orchestrator" \
  --order-by LastEventTime --descending --max-items 5

# View pricing calculator logs
aws logs describe-log-streams \
  --log-group-name "/aws/lambda/aws-solution-estimator-pricing-calculator" \
  --order-by LastEventTime --descending --max-items 5
```

### 4. Bedrock Agent Issues

**Check Agent Status**:
```bash
# Check conversation manager agent
aws bedrock-agent get-agent --agent-id L7NPRUCKGK --region us-east-1

# Check pricing specialist agent
aws bedrock-agent get-agent --agent-id O5HFSWXARC --region us-east-1
```

**Common Agent Issues**:
- **Agent Status**: Must be `PREPARED`
- **Agent Alias**: Must be `PREPARED` and accepting invocations
- **Model Access**: Ensure Claude 3 Haiku access is enabled

### 5. SSM Parameter Issues

**Verify Parameters**:
```bash
# Check conversation manager agent ID
aws ssm get-parameter \
  --name "/solution-estimator/aws-solution-estimator/conversation-manager-agent-id"

# Check pricing specialist agent ID
aws ssm get-parameter \
  --name "/solution-estimator/aws-solution-estimator/pricing-specialist-agent-id"
```

### 6. IAM Permission Issues

**Common Permission Problems**:
- Lambda functions can't invoke Bedrock Agents
- Lambda functions can't read SSM parameters
- API Gateway can't invoke Lambda functions

**Check IAM Roles**:
```bash
# Check conversation orchestrator role
aws iam get-role-policy \
  --role-name aws-solution-estimator-ConversationLambdaExecutionR-* \
  --policy-name ConversationOrchestrationAccess

# Check pricing calculator role
aws iam get-role-policy \
  --role-name aws-solution-estimator-PricingLambdaExecutionRole-* \
  --policy-name PricingCalculatorAccess
```

## 🧪 Testing Commands

### Basic Functionality Test
```bash
# Test greeting (should NOT trigger pricing)
curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "Hi!"}' | jq '.intent'

# Test vague request (should ask clarifying questions)
curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "I want to build a web app"}' | jq '.intent'

# Test specific request (should provide pricing)
curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "I need a web app for 1000 users with a database"}' | jq '.intent'
```

### Performance Test
```bash
# Test response times
time curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "Hi!"}' > /dev/null
```

### Error Handling Test
```bash
# Test empty message
curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": ""}' | jq '.intent'

# Test malformed JSON
curl -s -X POST https://ie060ve7d2.execute-api.us-east-1.amazonaws.com/prod/estimate \
  -H "Content-Type: application/json" \
  -d '{"message": "test"' | jq '.'
```

## 🔍 Monitoring and Alerts

### Key Metrics to Monitor
- **Lambda Duration**: Should be < 30 seconds for greetings, < 60 seconds for pricing
- **Lambda Errors**: Should be < 1% error rate
- **API Gateway 5xx Errors**: Should be minimal
- **Bedrock Agent Invocations**: Track usage and costs

### CloudWatch Alarms
Consider setting up alarms for:
- High Lambda error rates
- Long Lambda execution times
- API Gateway error rates
- Bedrock usage spikes

## 🚨 Emergency Procedures

### If the System is Down
1. **Check AWS Service Health**: Visit AWS Service Health Dashboard
2. **Verify Stack Status**: `aws cloudformation describe-stacks --stack-name aws-solution-estimator`
3. **Check Recent Deployments**: Review any recent changes
4. **Rollback if Needed**: Use CloudFormation rollback functionality

### If Costs are High
1. **Check Bedrock Usage**: Monitor token consumption
2. **Review Lambda Invocations**: Look for unexpected spikes
3. **Check API Gateway Requests**: Monitor for abuse or loops
4. **Set Billing Alarms**: Use AWS Budgets for cost monitoring

## 📞 Getting Help

### AWS Support Resources
- **AWS Documentation**: [Bedrock Agents](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- **AWS Support**: For production issues
- **AWS Forums**: Community support

### Debugging Steps
1. **Start Simple**: Test with "Hi!" first
2. **Check Logs**: Always check CloudWatch logs
3. **Verify Permissions**: Ensure IAM roles are correct
4. **Test Components**: Test each component individually
5. **Monitor Costs**: Keep an eye on usage and billing

---

## 🎯 Quick Fix Checklist

When encountering issues, check these in order:

- [ ] Is the CloudFormation stack in `UPDATE_COMPLETE` status?
- [ ] Are both Bedrock Agents in `PREPARED` status?
- [ ] Are the SSM parameters accessible?
- [ ] Do the Lambda functions have correct IAM permissions?
- [ ] Is the API Gateway routing to the correct Lambda function?
- [ ] Are there any recent errors in CloudWatch logs?
- [ ] Is Bedrock model access enabled for Claude 3 Haiku?

Most issues can be resolved by checking these basic components!
