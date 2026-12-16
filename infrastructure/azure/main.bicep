param location string = 'eastus2'
param apiImage string
param webImage string
param webOrigin string
@secure()
param pgPassword string
@secure()
param brokerUrl string
param outboundIps array = []
var suffix = uniqueString(resourceGroup().id)
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'dp${suffix}'
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
  }
}
resource blobs 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}
resource uploads 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobs
  name: 'imports'
  properties: { publicAccess: 'None' }
}
resource pg 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: 'dp-${suffix}'
  location: location
  sku: { name: 'Standard_B1ms', tier: 'Burstable' }
  properties: {
    version: '16'
    administratorLogin: 'datapulse'
    administratorLoginPassword: pgPassword
    storage: { storageSizeGB: 32 }
    backup: { backupRetentionDays: 7 }
  }
}
resource database 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: pg
  name: 'datapulse_db'
  properties: { charset: 'UTF8' }
}
resource firewall 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2024-08-01' = [for (ip,i) in outboundIps: {
  parent: pg
  name: 'aca-${i}'
  properties: { startIpAddress: ip, endIpAddress: ip }
}]
resource monitor 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'dp-logs-${suffix}'
  location: location
  properties: {
    retentionInDays: 30
    sku: { name: 'PerGB2018' }
  }
}
resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'dp-insights'
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: monitor.id
  }
}
resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'dp-${suffix}'
  location: location
  properties: {
    tenantId: tenant().tenantId
    enableRbacAuthorization: true
    sku: { family: 'A', name: 'standard' }
  }
}
resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'dp-env'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: monitor.properties.customerId
        sharedKey: monitor.listKeys().primarySharedKey
      }
    }
  }
}
resource apps 'Microsoft.App/containerApps@2024-03-01' = [for kind in ['api','worker','web']: {
  name: 'dp-${kind}'
  location: location
  identity: { type: 'SystemAssigned' }
  properties: {
    managedEnvironmentId: env.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: kind == 'worker' ? null : {
        external: true
        allowInsecure: false
        targetPort: kind == 'web' ? 3000 : 8000
      }
      secrets: kind == 'web' ? [] : [
        { name: 'broker', value: brokerUrl }
        { name: 'database', value: 'postgresql+psycopg://datapulse:${uriComponent(pgPassword)}@${pg.properties.fullyQualifiedDomainName}:5432/datapulse_db?sslmode=require' }
      ]
    }
    template: {
      scale: { minReplicas: kind == 'worker' ? 1 : 0, maxReplicas: 2 }
      containers: [
        {
          name: kind
          image: kind == 'web' ? webImage : apiImage
          command: kind == 'worker' ? ['celery','-A','worker:queue','worker','-c','2'] : null
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: kind == 'web' ? [] : [
            { name: 'DATABASE_URL', secretRef: 'database' }
            { name: 'BROKER_URL', secretRef: 'broker' }
            { name: 'WEB_ORIGIN', value: webOrigin }
          ]
        }
      ]
    }
  }
  dependsOn: [database,firewall]
}]
