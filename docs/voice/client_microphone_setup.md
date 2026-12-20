# Luminesce: Microphone Setup for Windows Clients

This guide enables microphone access in Microsoft Edge when using the Luminesce FastAPI web UI from a Windows 10 or Windows 11 client over a trusted local network.

> **Development/testing workaround only:** Treating an HTTP origin as secure bypasses an important browser protection. Only configure a Luminesce address you own and trust. Use HTTPS for a permanent deployment.

## 1. Identify the Luminesce URL

On the Windows client, open Luminesce in Microsoft Edge and copy the **exact origin** (protocol, host, and port) from the address bar.

For the mid-server, it may resemble:

```text
http://192.168.1.196:PORT
```

Replace `PORT` with the **actual Luminesce web UI port**. Do not copy a page path or trailing route. The Ollama API port (`11434`) is not automatically the Luminesce web UI port.

## 2. Allow the HTTP origin in Edge

1. In Microsoft Edge, open:

   ```text
   edge://flags/#unsafely-treat-insecure-origin-as-secure
   ```

2. Find **Insecure origins treated as secure**.
3. Enter the exact origin, for example `http://192.168.1.196:PORT` (with the real port).
4. Set the flag to **Enabled**.
5. Select **Relaunch** to restart Edge.
6. Return to the Luminesce site.

If you use multiple trusted local Luminesce origins, separate them with commas. Do not add untrusted sites.

## 3. Permit microphone access in Windows

### Windows 10

1. Open **Start > Settings > Privacy > Microphone**.
2. Enable **Microphone access for this device** and **Allow apps to access your microphone**.
3. Enable **Allow desktop apps to access your microphone**.

### Windows 11

1. Open **Start > Settings > Privacy & security > Microphone**.
2. Enable **Microphone access** and **Let apps access your microphone**.
3. Enable **Let desktop apps access your microphone**.

The Windows panels differ slightly, but the Edge flag procedure is the same.

## 4. Allow the microphone for the Luminesce site

1. Open the Luminesce web UI in Edge.
2. Trigger its microphone/speech-input control.
3. When Edge asks for microphone permission, choose **Allow**.
4. If previously blocked, open `edge://settings/content/microphone`, find the site's permission, and allow access; then reload Luminesce.

## 5. Quick verification

- The Luminesce page opens with the exact URL added to the flag.
- The microphone control prompts for access, or already has permission.
- Speaking into the microphone produces recognizable speech input in Luminesce.

If it still fails, check the selected input device in Windows and Edge, confirm no app is monopolizing the microphone, and inspect `edge://webrtc-internals` while testing. Also make sure you entered the **web UI** port rather than the Ollama API port.

## 6. Cleanup / future deployment

When Luminesce is served over properly configured HTTPS, remove the HTTP origin from the flag and return it to **Default**. Relaunch Edge.

## References

- [W3C Secure Contexts](https://w3c.github.io/webappsec-secure-contexts/)
- [Microsoft: Windows microphone permissions](https://support.microsoft.com/windows)
- [Microsoft Edge microphone site settings](edge://settings/content/microphone) (open directly in Edge)

---

*Luminesce installation notes: client-side microphone setup for Edge on Windows 10 and Windows 11.*
