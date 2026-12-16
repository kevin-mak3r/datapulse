param location string = 'eastus2'
resource broker 'Microsoft.Cache/redisEnterprise@2025-04-01' = {
  name: 'dp-${uniqueString(resourceGroup().id)}'
  location: location
  sku: { name: 'Balanced_B0' }
  properties: {
    minimumTlsVersion: '1.2'
    highAvailability: 'Disabled'
  }
}
resource db 'Microsoft.Cache/redisEnterprise/databases@2025-04-01' = {
  parent: broker
  name: 'default'
  properties: {
    clientProtocol: 'Encrypted'
    clusteringPolicy: 'NoCluster'
    evictionPolicy: 'NoEviction'
    accessKeysAuthentication: 'Enabled'
    port: 10000
  }
}
output host string = broker.properties.hostName
