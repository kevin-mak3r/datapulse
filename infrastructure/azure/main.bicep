targetScope = 'resourceGroup'

param location string = 'eastus2'

@description('Backend image accessible from Azure Container Apps. Use an immutable digest for a release.')
param apiImage string

@description('HTTPS origin of the authenticated web client, without a path or trailing slash.')
param webOrigin string

@secure()
param pgPassword string

@description('Enable only after the manual migration job succeeds.')
param deployApps bool = false

var suffix = uniqueString(resourceGroup().id)
var workloadProfile = 'Consumption'
var databaseName = 'datapulse_db'

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'dp-vnet'
  location: location
  properties: {
    addressSpace: { addressPrefixes: ['10.64.0.0/16'] }
    subnets: [
      {
        name: 'container-apps'
        properties: {
          addressPrefix: '10.64.0.0/24'
          delegations: [{ name: 'container-apps', properties: { serviceName: 'Microsoft.App/environments' } }]
        }
      }
      {
        name: 'postgresql'
        properties: {
          addressPrefix: '10.64.1.0/27'
          delegations: [{ name: 'postgresql', properties: { serviceName: 'Microsoft.DBforPostgreSQL/flexibleServers' } }]
        }
      }
      {
        name: 'private-endpoints'
        properties: {
          addressPrefix: '10.64.1.32/27'
          privateEndpointNetworkPolicies: 'Disabled'
        }
      }
    ]
  }
}

resource pgDns 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: 'datapulse.private.postgres.database.azure.com'
  location: 'global'
}

resource pgDnsLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: pgDns
  name: 'datapulse'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: vnet.id }
  }
}

resource pg 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: 'dp-${suffix}'
  location: location
  sku: { name: 'Standard_B1ms', tier: 'Burstable' }
  properties: {
    version: '17'
    administratorLogin: 'datapulse'
    administratorLoginPassword: pgPassword
    storage: { storageSizeGB: 32 }
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
    network: {
      publicNetworkAccess: 'Disabled'
      delegatedSubnetResourceId: '${vnet.id}/subnets/postgresql'
      privateDnsZoneArmResourceId: pgDns.id
    }
  }
  dependsOn: [pgDnsLink]
}

resource database 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2024-08-01' = {
  parent: pg
  name: databaseName
  properties: { charset: 'UTF8' }
}

resource broker 'Microsoft.Cache/redisEnterprise@2025-07-01' = {
  name: 'dp-broker-${suffix}'
  location: location
  sku: { name: 'Balanced_B0' }
  properties: {
    encryption: {}
    highAvailability: 'Disabled'
    minimumTlsVersion: '1.2'
    publicNetworkAccess: 'Disabled'
  }
}

resource brokerDb 'Microsoft.Cache/redisEnterprise/databases@2025-07-01' = {
  parent: broker
  name: 'default'
  properties: {
    accessKeysAuthentication: 'Enabled'
    clientProtocol: 'Encrypted'
    clusteringPolicy: 'NoCluster'
    evictionPolicy: 'NoEviction'
    port: 10000
  }
}

resource redisDns 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: 'privatelink.redis.azure.net'
  location: 'global'
}

resource redisDnsLink 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: redisDns
  name: 'datapulse'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: vnet.id }
  }
}

resource redisEndpoint 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: 'dp-redis-private'
  location: location
  properties: {
    subnet: { id: '${vnet.id}/subnets/private-endpoints' }
    privateLinkServiceConnections: [{
      name: 'redis'
      properties: {
        privateLinkServiceId: broker.id
        groupIds: ['redisEnterprise']
      }
    }]
  }
  dependsOn: [brokerDb]
}

resource redisDnsGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: redisEndpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [{
      name: 'redis'
      properties: { privateDnsZoneId: redisDns.id }
    }]
  }
}

resource monitor 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'dp-logs-${suffix}'
  location: location
  properties: {
    retentionInDays: 30
    sku: { name: 'PerGB2018' }
  }
}

resource env 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'dp-env'
  location: location
  properties: {
    vnetConfiguration: {
      infrastructureSubnetId: '${vnet.id}/subnets/container-apps'
      internal: true
    }
    workloadProfiles: [{ name: workloadProfile, workloadProfileType: workloadProfile }]
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: monitor.properties.customerId
        sharedKey: monitor.listKeys().primarySharedKey
      }
    }
  }
}

module internalDns 'internal-dns.bicep' = {
  name: 'dp-container-apps-dns'
  params: {
    zoneName: env.properties.defaultDomain!
    address: env.properties.staticIp!
    vnetId: vnet.id
  }
}

var secrets = [
  {
    name: 'database'
    value: 'postgresql+psycopg://datapulse:${uriComponent(pgPassword)}@${pg.properties.fullyQualifiedDomainName}:5432/${database.name}?sslmode=verify-full&sslrootcert=/etc/ssl/certs/ca-certificates.crt'
  }
  {
    name: 'broker'
    value: 'rediss://:${uriComponent(brokerDb.listKeys().primaryKey)}@${broker.properties.hostName}:10000/0?ssl_cert_reqs=required&ssl_check_hostname=True'
  }
]

var connections = [
  { name: 'DATABASE_URL', secretRef: 'database' }
  { name: 'BROKER_URL', secretRef: 'broker' }
]

resource migration 'Microsoft.App/jobs@2024-03-01' = {
  name: 'dp-migrate'
  location: location
  properties: {
    environmentId: env.id
    workloadProfileName: workloadProfile
    configuration: {
      triggerType: 'Manual'
      replicaTimeout: 600
      replicaRetryLimit: 0
      manualTriggerConfig: { parallelism: 1, replicaCompletionCount: 1 }
      secrets: secrets
    }
    template: {
      containers: [{
        name: 'migrate'
        image: apiImage
        command: ['alembic', 'upgrade', 'head']
        env: connections
        resources: { cpu: json('0.25'), memory: '0.5Gi' }
      }]
    }
  }
  dependsOn: [redisDnsGroup, redisDnsLink]
}

var appsConfig = [
  {
    name: 'api'
    command: ['uvicorn', 'main:app', '--host', '0.0.0.0', '--no-access-log']
    resources: { cpu: json('0.5'), memory: '1Gi' }
    minReplicas: 0
    maxReplicas: 2
  }
  {
    name: 'worker'
    command: ['celery', '-A', 'worker:queue', 'worker', '-l', 'INFO', '-c', '2']
    resources: { cpu: json('0.5'), memory: '1Gi' }
    minReplicas: 1
    maxReplicas: 1
  }
  {
    name: 'dispatcher'
    command: ['python', 'dispatch.py']
    resources: { cpu: json('0.25'), memory: '0.5Gi' }
    minReplicas: 1
    maxReplicas: 1
  }
]

resource apps 'Microsoft.App/containerApps@2024-03-01' = [for app in appsConfig: if (deployApps) {
  name: 'dp-${app.name}'
  location: location
  properties: {
    environmentId: env.id
    workloadProfileName: workloadProfile
    configuration: {
      activeRevisionsMode: 'Single'
      // The environment's internal load balancer limits ingress to the virtual network.
      ingress: app.name == 'api' ? {
        external: true
        allowInsecure: false
        targetPort: 8000
        transport: 'auto'
      } : null
      secrets: secrets
    }
    template: {
      scale: { minReplicas: app.minReplicas, maxReplicas: app.maxReplicas }
      containers: [{
        name: app.name
        image: apiImage
        command: app.command
        resources: app.resources
        env: app.name == 'api' ? concat(connections, [{ name: 'WEB_ORIGIN', value: webOrigin }]) : connections
        probes: app.name == 'api' ? [{
          type: 'Readiness'
          httpGet: { path: '/api/health', port: 8000 }
          periodSeconds: 10
        }] : []
      }]
    }
  }
  dependsOn: [redisDnsGroup, redisDnsLink]
}]

output migrationJobName string = migration.name
output containerAppsEnvironmentName string = env.name
output apiFqdn string = deployApps ? apps[0]!.properties.configuration.ingress.fqdn! : ''
