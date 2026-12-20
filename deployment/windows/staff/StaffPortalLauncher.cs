// KARE ULM Staff Portal launcher (tiny, zero-dependency).
// Remembers the Main Faculty Server address, health-checks it, then
// opens the web portal in Edge/Chrome app mode (--app=). Built with
// the in-box Windows csc.exe by build-staff-portal.ps1; the
// __DEFAULT_SERVER_HOST__ placeholder is replaced at build time for
// pre-configured lab builds.
using System;
using System.Diagnostics;
using System.IO;
using System.Net;

internal static class StaffPortalLauncher
{
    private const string DefaultServerHost = "__DEFAULT_SERVER_HOST__";

    private static string ConfigFile()
    {
        string dir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "KARE_ULM_Staff");
        Directory.CreateDirectory(dir);
        return Path.Combine(dir, "server.txt");
    }

    private static string NormalizeUrl(string raw)
    {
        string value = (raw ?? "").Trim().Replace(" ", "");
        if (value.StartsWith("http://", StringComparison.OrdinalIgnoreCase) ||
            value.StartsWith("https://", StringComparison.OrdinalIgnoreCase))
        {
            return value.TrimEnd('/');
        }
        if (value.Contains(":"))
        {
            return "http://" + value;
        }
        return "http://" + value + ":8000";
    }

    private static string PromptForServer()
    {
        Console.WriteLine("==================================================");
        Console.WriteLine("  KARE ULM - Staff & Admin Portal Setup");
        Console.WriteLine("==================================================");
        Console.WriteLine("Enter the Main Faculty PC Name or IP on your lab network.");
        Console.WriteLine("Examples: LAB1-SERVER   or   192.168.1.10   or   http://LAB1-SERVER:8000");
        while (true)
        {
            Console.Write("Server Host: ");
            string host = Console.ReadLine();
            if (host != null) host = host.Replace(" ", "");
            if (!String.IsNullOrEmpty(host)) return NormalizeUrl(host);
            Console.WriteLine("Please enter a host name or IP address.");
        }
    }

    private static string LoadOrAskServer()
    {
        string file = ConfigFile();
        if (File.Exists(file))
        {
            string saved = File.ReadAllText(file).Trim();
            if (!String.IsNullOrEmpty(saved)) return NormalizeUrl(saved);
            File.Delete(file);
        }
        if (!String.IsNullOrEmpty(DefaultServerHost))
        {
            string url = NormalizeUrl(DefaultServerHost);
            File.WriteAllText(file, url + Environment.NewLine);
            Console.WriteLine("Using pre-configured faculty server: " + url);
            return url;
        }
        string prompted = PromptForServer();
        File.WriteAllText(file, prompted + Environment.NewLine);
        Console.WriteLine("Saved. To change the server later, delete " + file + " and run this again.");
        return prompted;
    }

    private static bool HealthCheck(string serverUrl)
    {
        try
        {
            HttpWebRequest request = (HttpWebRequest)WebRequest.Create(serverUrl + "/api/v1/health");
            request.Method = "GET";
            request.Timeout = 4000;
            request.ReadWriteTimeout = 4000;
            using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
            {
                return (int)response.StatusCode >= 200 && (int)response.StatusCode < 300;
            }
        }
        catch
        {
            return false;
        }
    }

    private static string FindOnPath(string fileName)
    {
        string pathEnv = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (string dir in pathEnv.Split(Path.PathSeparator))
        {
            if (String.IsNullOrEmpty(dir)) continue;
            string candidate = Path.Combine(dir.Trim(), fileName);
            if (File.Exists(candidate)) return candidate;
        }
        return null;
    }

    private static string FirstExisting(params string[] candidates)
    {
        foreach (string candidate in candidates)
        {
            if (candidate != null && File.Exists(candidate)) return candidate;
        }
        return null;
    }

    private static bool TryLaunchApp(string exePath, string url)
    {
        if (exePath == null) return false;
        try
        {
            Process.Start(new ProcessStartInfo(exePath, "--app=\"" + url + "\"") { UseShellExecute = true });
            return true;
        }
        catch
        {
            return false;
        }
    }

    private static bool OpenPortal(string url)
    {
        string programFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
        string programFilesX86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
        string edge = FindOnPath("msedge.exe");
        if (edge == null)
        {
            edge = FirstExisting(
                Path.Combine(programFilesX86, "Microsoft", "Edge", "Application", "msedge.exe"),
                Path.Combine(programFiles, "Microsoft", "Edge", "Application", "msedge.exe"));
        }
        if (TryLaunchApp(edge, url)) return true;

        string chrome = FirstExisting(
            Path.Combine(programFiles, "Google", "Chrome", "Application", "chrome.exe"),
            Path.Combine(programFilesX86, "Google", "Chrome", "Application", "chrome.exe"));
        if (TryLaunchApp(chrome, url)) return true;

        try
        {
            Process.Start(new ProcessStartInfo(url) { UseShellExecute = true });
            return true;
        }
        catch
        {
            return false;
        }
    }

    private static int RetryCountFromEnv()
    {
        string raw = Environment.GetEnvironmentVariable("KARE_ULM_STAFF_HEALTH_RETRIES");
        int parsed;
        if (!String.IsNullOrEmpty(raw) && Int32.TryParse(raw, out parsed) && parsed > 0) return parsed;
        return 6;
    }

    public static int Main()
    {
        string serverUrl = LoadOrAskServer();
        int retries = RetryCountFromEnv();
        while (true)
        {
            bool reachable = false;
            for (int attempt = 0; attempt < retries; attempt++)
            {
                Console.WriteLine("Connecting to " + serverUrl + " ...");
                if (HealthCheck(serverUrl))
                {
                    reachable = true;
                    break;
                }
                if (attempt + 1 < retries)
                {
                    Console.WriteLine("Server not reachable yet - the faculty PC may still be starting. Retrying...");
                    System.Threading.Thread.Sleep(2000);
                }
            }
            if (reachable) break;

            Console.WriteLine();
            Console.WriteLine("Cannot reach the faculty server at " + serverUrl);
            Console.WriteLine("Please check: faculty PC is on, the KARE ULM server app is running, and this PC is on the lab network.");
            if (!String.IsNullOrEmpty(Environment.GetEnvironmentVariable("KARE_ULM_STAFF_NO_PAUSE")))
            {
                return 2;
            }
            Console.Write("Press Enter to retry, C to change server, X to exit: ");
            string choice = Console.ReadLine();
            string normalized = choice == null ? "" : choice.Trim();
            if (String.Equals(normalized, "X", StringComparison.OrdinalIgnoreCase)) return 2;
            if (String.Equals(normalized, "C", StringComparison.OrdinalIgnoreCase))
            {
                try { File.Delete(ConfigFile()); } catch { }
                serverUrl = LoadOrAskServer();
            }
        }

        Console.WriteLine("Opening KARE ULM Staff Portal...");
        return OpenPortal(serverUrl) ? 0 : 2;
    }
}
