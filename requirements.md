# This tool will be designed to make easier and faster tasks that are done often in Meraki

- Not every Meraki feature will be present, but tool will be expandable if needed

- Should be able to select network cluster
  - Treat each Meraki network as a selectable cluster in a network option menu
- Refresh cached network, device, port, client, and VLAN data for each selected action
- Enter `q` at any prompt to quit the program
- On first run, securely prompt for the user's Meraki API key and save it in that Windows user's Credential Manager after the key is accepted by the Dashboard API
- Build a standalone Windows executable by running `.\build.ps1`; the resulting `build\windows\dist\MerakiLookup.exe` does not contain or share API keys
- Build a Windows installer by running `.\build-installer.ps1` after installing Inno Setup 6; it installs to `C:\Program Files\Meraki` and offers an optional System PATH checkbox
- Search one free-text query across partial IPs, MACs, switch port names, and client descriptions on the selected network
  - Search client history for up to 31 days, including offline clients; show status, last-seen time, and last reported location
  - For a full MAC address (12 hex digits, optionally separated by colons or hyphens), offer an optional live MAC-table search across the selected network's switches
  - Label MAC-table observations separately from client history; show all matching interfaces and VLANs, including possible uplinks
  - Offer port actions for a MAC-table observation only when its interface exactly matches a port ID on that switch
  - Report failed or unreachable switches; a blocked MAC may not be learned in the live MAC table, so no match does not prove a device is disconnected
  - Live searches can take time and use the shared API request budget; they do not change sticky MAC lists
  - Treat dotted numeric fragments as literal IP substrings, preserving dots exactly
  - Support CIDR subnet searches (for example, `10.11.0.0/16`) across client IP addresses
  - Treat colon-delimited fragments as MAC searches and show matches in a selectable list
  - On the results prompt, Enter starts another search and 0 returns to the network menu
  - For a single client match, prompt to open its switch port; declining returns directly to search
  - Connected switch and switch port should be presented when a client is looked up, with option to go to that switch port
  - Support bulk IP lookups for existing Tenable workflows; entering `0` cancels to the selected network menu
- Show recent clients reported on a specific switch port from that port's action menu, including their online/offline status
- Clear the Sticky MAC allow list from that port's action menu
  - Require explicit confirmation and preserve the port's access policy
- Cycle a specific switch port
  - Require explicit confirmation because connected devices will be interrupted
  - Treat a successful cycle request as completed without polling the API afterward
- Run a cable test on a specific switch port
  - Retrieve the job using its cableTestId and display per-port and wire-pair results
  - Retry job status checks after a lost API connection for up to 60 seconds
- Change a switch port's VLAN from that port's action menu
  - Use the appliance VLAN list when available, or enter a VLAN ID for switch-only networks
  - Require explicit confirmation before changing a port VLAN
- Ability to look at VLAN list
  - Use appliance VLANs for networks with a Meraki security appliance
  - Otherwise, list VLAN-mode Layer 3 interfaces configured on Meraki switches or switch stacks
  - Filter VLANs by ID, name, subnet, or gateway

- ## This represents the starting point for this CLI tool that will (hopefully) make it easier to do basic Meraki tasks when necessary

- ### Language

  - Python 3.14.7

- ### Windows executable build

  - Run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build.ps1` from the project folder if PowerShell blocks local scripts
  - The build script creates a local `build\windows\.venv` and installs the pinned dependencies from `requirements-build.txt`
  - The executable is written to `build\windows\dist\MerakiLookup.exe`
  - Each coworker enters their own API key the first time they run the executable; the key is stored per Windows user in Credential Manager
  - First create `build\windows\dist\MerakiLookup.exe` with `.\build.ps1`, then install Inno Setup 6 or 7 and run `.\build-installer.ps1` to create `dist\MerakiLookup-Setup.exe`
  - The installer requires administrator approval, installs under `C:\Program Files\Meraki`, and optionally adds that directory to the System PATH
  - The installer adds a Start Menu shortcut; uninstalling removes the PATH entry if it is present
