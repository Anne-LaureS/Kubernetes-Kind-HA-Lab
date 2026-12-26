# Relais UDP->TCP (lab purple team, voir section 15 du README). A lancer dans une fenêtre
# PowerShell dédiée, EN PARALLÈLE du kubectl port-forward (fenêtre séparée : lancer les deux dans
# la même fenêtre tue le port-forward). Reçoit le syslog UDP de pfSense (Remote Logging) sur l'IP
# DMZ de l'hôte Windows, et retransmet chaque datagramme en TCP vers le port-forward local
# (kubectl port-forward --address <IP-DMZ> pod/wazuh-manager-master-0 6514:6514), qui l'achemine
# jusqu'au relais TCP->UDP interne au pod (tcp_udp_relay.py).
param(
    [string]$ListenAddress = "192.168.50.102",
    [int]$ListenPort = 514,
    [string]$ForwardAddress = "192.168.50.102",
    [int]$ForwardPort = 6514
)

Add-Type -AssemblyName System.Net

$listenEndpoint = New-Object System.Net.IPEndPoint ([System.Net.IPAddress]::Parse($ListenAddress)), $ListenPort
$udpListener = New-Object System.Net.Sockets.UdpClient
$udpListener.Client.Bind($listenEndpoint)

Write-Host "Relais UDP $ListenAddress`:$ListenPort -> TCP $ForwardAddress`:$ForwardPort"

while ($true) {
    $remoteEndpoint = New-Object System.Net.IPEndPoint ([System.Net.IPAddress]::Any), 0
    $data = $udpListener.Receive([ref]$remoteEndpoint)
    try {
        $tcpClient = New-Object System.Net.Sockets.TcpClient
        $tcpClient.Connect($ForwardAddress, $ForwardPort)
        $stream = $tcpClient.GetStream()
        $stream.Write($data, 0, $data.Length)
        $stream.Close()
        $tcpClient.Close()
        Write-Host "[$((Get-Date).ToString('HH:mm:ss'))] Reçu $($data.Length) octets de $($remoteEndpoint) -> transféré en TCP"
    } catch {
        Write-Host "Erreur de transfert : $_"
    }
}
