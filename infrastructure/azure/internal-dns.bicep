param zoneName string
param address string
param vnetId string

resource zone 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: zoneName
  location: 'global'
}

resource link 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: zone
  name: 'datapulse'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: vnetId }
  }
}

resource addresses 'Microsoft.Network/privateDnsZones/A@2024-06-01' = [for record in ['*', '@']: {
  parent: zone
  name: record
  properties: {
    ttl: 300
    aRecords: [{ ipv4Address: address }]
  }
}]
