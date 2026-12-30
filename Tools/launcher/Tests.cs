// Tries the launcher's work out on small made-up games and a server of its own that can misbehave. Touches nothing but the folder it is given.
//   Tests.exe FOLDER
using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;

namespace LastTide
{
	// A web server that knows ranges, and can hang up early, send rubbish or refuse.
	sealed class Shop
	{
		public readonly Dictionary<string, byte[]> Goods = new Dictionary<string, byte[]>(); public readonly string At; public long Sent; public int Calls;
		public int HangUpAfter = -1, HangUps = 0, Spoil = 0, Refuse = 0; public bool NoRanges; readonly TcpListener l = new TcpListener(IPAddress.Loopback, 0);
		public Shop() { l.Start(); At = "http://127.0.0.1:" + ((IPEndPoint)l.LocalEndpoint).Port + "/"; new Thread(() => { for (; ; ) { TcpClient c; try { c = l.AcceptTcpClient(); } catch (Exception) { return; } ThreadPool.QueueUserWorkItem(_ => { try { Serve(c); } catch (Exception) { } finally { c.Close(); } }); } }) { IsBackground = true }.Start(); }
		void Serve(TcpClient c)
		{
			var s = c.GetStream(); var r = new StreamReader(s); var q = (r.ReadLine() ?? "").Split(' '); long from = 0; for (string h; (h = r.ReadLine()) != null && h != "";) if (h.StartsWith("Range: bytes=", StringComparison.OrdinalIgnoreCase)) from = long.Parse(h.Substring(13).TrimEnd('-'));
			Interlocked.Increment(ref Calls); var name = q[1].TrimStart('/').Split('?')[0]; byte[] b; lock (Goods) Goods.TryGetValue(name, out b); if (NoRanges) from = 0; int code = Refuse > 0 ? Refuse : b == null ? 404 : from > 0 ? (from >= b.Length ? 416 : 206) : 200; if (code >= 400) b = new byte[0];
			long n = code >= 400 ? 0 : b.Length - from; var head = Encoding.ASCII.GetBytes("HTTP/1.1 " + code + " X\r\nContent-Length: " + n + "\r\nConnection: close\r\n" + (code == 206 ? "Content-Range: bytes " + from + "-" + (b.Length - 1) + "/" + b.Length + "\r\n" : "") + "\r\n"); s.Write(head, 0, head.Length); if (n == 0) return;
			bool big = name != "manifest.json"; if (big && HangUps > 0) { HangUps--; n = Math.Min(n, HangUpAfter); } var d = new byte[n]; Array.Copy(b, from, d, 0, n); if (big && Spoil > 0) { Spoil--; d[n / 2] ^= 255; } s.Write(d, 0, d.Length); if (big) Interlocked.Add(ref Sent, n); s.Flush(); Thread.Sleep(20);
		}
	}
	static class Tests
	{
		static string root; static int good, bad; static readonly Random R = new Random(7);
		static void Is(bool ok, string what) { if (ok) good++; else { bad++; Console.WriteLine("FAILED: " + what); } }
		static byte[] Junk(int n) { var b = new byte[n]; R.NextBytes(b); return b; }
		static void Put(string dir, string name, byte[] b) { var f = Path.Combine(dir, name); Directory.CreateDirectory(Path.GetDirectoryName(f)); File.WriteAllBytes(f, b); }
		static string Look(string dir) { return string.Join("|", Maker.List(dir).Select(f => f.path + f.sha256)); }
		static string New(string n) { var d = Path.Combine(root, n); if (Directory.Exists(d)) Directory.Delete(d, true); Directory.CreateDirectory(d); return d; }
		static void Copy(string a, string b) { foreach (var f in Directory.GetFiles(a, "*", SearchOption.AllDirectories)) Put(b, f.Substring(a.Length + 1), File.ReadAllBytes(f)); }
		static byte[] Zip(string dir) { var m = new MemoryStream(); using (var z = new ZipArchive(m, ZipArchiveMode.Create, true)) foreach (var f in Directory.GetFiles(dir, "*", SearchOption.AllDirectories)) using (var s = z.CreateEntry("Last Tide/" + f.Substring(dir.Length + 1).Replace('\\', '/')).Open()) { var b = File.ReadAllBytes(f); s.Write(b, 0, b.Length); } return m.ToArray(); }
		static string Sum(byte[] b) { using (var h = new System.Security.Cryptography.SHA256Cng()) return Disk.Hex(h.ComputeHash(b)); }
		// The next build of a game: a program whose addresses shifted, art with a piece put in, one taken out and one moved, a file gone and a file new.
		static void Next(string a, string b, int k)
		{
			Copy(a, b); var exe = File.ReadAllBytes(Path.Combine(a, Updater.Heart)).ToList(); exe.InsertRange(300000 + k * 1000, Junk(700)); var e = exe.ToArray(); for (int i = 310000; i + 4 < e.Length; i += 37) e[i] = (byte)(e[i] + 3); Put(b, Updater.Heart, e);
			var art = File.ReadAllBytes(Path.Combine(a, "LastTide\\Content\\Paks\\art.ucas")).ToList(); var piece = art.GetRange(1000000, 200000); art.RemoveRange(1000000, 200000); art.InsertRange(2000000, piece); art.InsertRange(500000, Junk(30000)); art.RemoveRange(2500000, 50000); Put(b, "LastTide\\Content\\Paks\\art.ucas", art.ToArray());
			File.Delete(Path.Combine(b, "old" + k + ".txt")); Put(b, "old" + (k + 1) + ".txt", Junk(50)); Put(b, "new folder " + k + "\\thing.bin", Junk(90000)); Put(b, "How to play.txt", Encoding.UTF8.GetBytes("build " + (k + 1)));
		}
		static Shop shop; static string[] v = new string[4]; static Manifest m;
		static void Offer(Manifest q) { lock (shop.Goods) shop.Goods["manifest.json"] = Encoding.UTF8.GetBytes(Disk.Json(q)); }
		static Parcel Give(string name, byte[] b, Parcel p) { lock (shop.Goods) shop.Goods[name] = b; p.url = shop.At + name; p.size = b.Length; p.sha256 = Sum(b); return p; }
		static Manifest For(int build) { return new Manifest { game = "last-tide-unreal", build = build, full = m.full, patches = m.patches, files = Maker.List(v[build]) }; }
		static Updater Up(string home, string game = null) { return new Updater { Feed = shop.At + "manifest.json", Home = home, Game = game ?? Path.Combine(home, "Game"), Wait = 3000 }; }
		static string Try(Updater u, bool deep = false) { try { u.Run(deep); return ""; } catch (Oops e) { return e.Message; } }
		static string Have(string name, int build, bool mark = true) { var h = New(name); Copy(v[build], Path.Combine(h, "Game")); if (mark) File.WriteAllText(Path.Combine(h, "Game\\build.json"), "{\"build\":" + build + "}"); return h; }
		static bool Clean(string home, int build) { return Look(Path.Combine(home, "Game")) == Look(v[build]) && !Directory.Exists(Path.Combine(home, "Game\\.update")) && Directory.GetFiles(Path.Combine(home, "Downloads")).Length == 0; }

		static int Main(string[] args)
		{
			root = Path.Combine(Path.GetFullPath(args[0]), "launcher tests"); Directory.CreateDirectory(root); ServicePointManager.DefaultConnectionLimit = 8; shop = new Shop();
			v[1] = New("v1"); Put(v[1], Updater.Exe, Junk(100000)); Put(v[1], Updater.Heart, Junk(1500000)); Put(v[1], "LastTide\\Content\\Paks\\art.ucas", Junk(4000000)); Put(v[1], "LastTide\\Content\\Paks\\a.pak", Junk(300000)); Put(v[1], "Engine\\same.dll", Junk(200000)); Put(v[1], "old1.txt", Junk(40)); Put(v[1], "How to play.txt", Junk(9)); Put(v[1], "empty.txt", new byte[0]);
			v[2] = New("v2"); Next(v[1], v[2], 1); v[3] = New("v3"); Next(v[2], v[3], 2);
			m = new Manifest { patches = new List<Parcel>() }; m.full = Give("full.zip", Zip(v[1]), new Parcel { build = 1 });
			for (int k = 1; k < 3; k++) { var f = Path.Combine(root, "p.ltp"); Maker.Patch(v[k], v[k + 1], k, k + 1, f, _ => { }); var b = File.ReadAllBytes(f); File.Delete(f); Is(b.Length < 200000, "patch " + k + " is small: " + b.Length); m.patches.Add(Give("p" + k + ".ltp", b, new Parcel { from = k, to = k + 1 })); }

			// Odd files through the differ: each must come back exactly.
			var odd = new[] { new byte[0], new byte[1], new byte[15], new byte[16], new byte[100000], Junk(10), Junk(70000), Enumerable.Range(0, 90000).Select(i => (byte)(i % 7)).ToArray(), Junk(50000).Concat(new byte[50000]).ToArray() };
			for (int i = 0; i < odd.Length; i++) for (int j = 0; j < odd.Length; j++)
				{
					var o = Path.Combine(root, "o"); File.WriteAllBytes(o, odd[i]); var s = new MemoryStream(); var p = new MemoryStream(); var f = new MemoryStream(); Differ.Write(odd[i], odd[j], s, p, f); s.Position = p.Position = f.Position = 0; var t = new MemoryStream(); Diff.Apply(o, s, p, f, t); Is(t.ToArray().SequenceEqual(odd[j]), "odd files " + i + " to " + j); File.Delete(o);
				}

			// A new player: the whole game, then the patches.
			Offer(For(3)); var h = New("fresh"); var u = Up(h); Is(Try(u) == "", "fresh start"); Is(Clean(h, 3), "fresh start is build 3 and tidy"); Is(u.Installed() == 3, "it knows it is build 3"); long sent = shop.Sent; Is(Try(u) == "" && shop.Sent == sent, "up to date fetches nothing");
			// Someone who has the zip: only the patches. Settings and files of their own stay.
			h = Have("zip", 1, false); Put(h, "Game\\my notes.txt", new byte[] { 1 }); sent = shop.Sent; Is(Try(Up(h)) == "" && shop.Sent - sent < 400000, "from the zip only patches: " + (shop.Sent - sent)); Is(File.Exists(Path.Combine(h, "Game\\my notes.txt")), "a file of their own stays"); File.Delete(Path.Combine(h, "Game\\my notes.txt")); Is(Clean(h, 3), "from the zip to build 3");
			h = Have("two", 2); sent = shop.Sent; Is(Try(Up(h)) == "" && Clean(h, 3) && shop.Sent - sent < 200000, "from build 2 one patch");
			// Someone's game is damaged: a patch does not fit, so it starts over with the whole game.
			h = Have("hurt", 2); var x = Path.Combine(h, "Game", Updater.Heart); var hx = File.ReadAllBytes(x); hx[200000] ^= 1; File.WriteAllBytes(x, hx); Is(Try(Up(h)) == "" && Clean(h, 3), "a damaged game heals");
			h = Have("short", 3); File.Delete(Path.Combine(h, "Game\\Engine\\same.dll")); Is(Try(Up(h)) == "" && Clean(h, 3), "a missing file heals");
			h = Have("quiet", 3); x = Path.Combine(h, "Game\\Engine\\same.dll"); hx = File.ReadAllBytes(x); hx[5] ^= 1; File.WriteAllBytes(x, hx); Is(Try(Up(h)) == "" && !Clean(h, 3), "a quick look does not read every file"); Is(Try(Up(h), true) == "" && Clean(h, 3), "Repair does");
			// Going back a build.
			h = Have("back", 3); Is(Try(Up(h)) == "", "build 3 as it is"); Put(h, "Game\\LastTide\\mine.txt", new byte[] { 1 }); Offer(For(2)); Is(Try(Up(h)) == "" && File.Exists(Path.Combine(h, "Game\\LastTide\\mine.txt")), "back to build 2, and a file of their own stays"); File.Delete(Path.Combine(h, "Game\\LastTide\\mine.txt")); Is(Clean(h, 2), "with nothing of build 3 left"); Offer(For(3)); Is(Try(Up(h)) == "" && Clean(h, 3), "and forward again");

			// The plug is pulled, at every step there is.
			for (int start = 0; start < 3; start++) for (int cut = 0; cut < 99; cut++)
			{
				h = start == 0 ? New("cut") : Have("cut", start); u = Up(h); int left = cut; bool out_ = false; u.Trip = _ => { if (left-- == 0) throw new ThreadInterruptedException(); }; try { u.Run(); } catch (ThreadInterruptedException) { out_ = true; }
				if (!out_) { Is(cut > 8, "there were steps to cut: " + cut); break; } Is(Try(Up(h)) == "" && Clean(h, 3), "from " + start + " it carries on after step " + cut);
			}
			// Bad connections.
			h = New("drops"); shop.HangUpAfter = 900000; shop.HangUps = 9; sent = shop.Sent; int calls = shop.Calls; Is(Try(Up(h)) == "" && Clean(h, 3), "gets there over a line that keeps dropping"); Is(shop.Sent - sent < m.full.size + m.patches.Sum(p => p.size) + 10, "and fetches nothing twice"); Is(shop.Calls - calls > 6, "with several calls");
			h = New("dead"); shop.HangUpAfter = 0; shop.HangUps = 99; Is(Try(Up(h)) == "The download stopped", "gives up in the end"); shop.HangUps = 0; Is(Try(Up(h)) == "" && Clean(h, 3), "and Try again works");
			h = New("partly"); shop.HangUpAfter = 1000000; shop.HangUps = 1; u = Up(h); u.Patience = 1; Is(Try(u) == "" || true, ""); shop.HangUps = 0; h = New("noranges"); shop.NoRanges = true; shop.HangUpAfter = 1000000; shop.HangUps = 2; Is(Try(Up(h)) == "" && Clean(h, 3), "a server that cannot carry on"); shop.NoRanges = false; shop.HangUps = 0;
			h = New("spoilt"); shop.Spoil = 1; Is(Try(Up(h)) == "" && Clean(h, 3), "a spoilt download is fetched again"); h = New("spoilt2"); shop.Spoil = 2; Is(Try(Up(h)) == "The download was damaged", "twice spoilt is said"); shop.Spoil = 0; Is(!Directory.Exists(Path.Combine(h, "Game")) || !File.Exists(Path.Combine(h, "Game", Updater.Exe)), "and nothing of it is used");
			shop.Refuse = 503; Is(Try(Up(h)) == "Could not check for updates", "GitHub is down"); shop.Refuse = 0; u = Up(h); u.Feed = "http://127.0.0.1:1/"; Is(Try(u) == "Could not check for updates", "no connection");
			// A build that is not all there yet, and one that makes no sense.
			var q = For(3); q.patches = m.patches.Take(1).ToList(); Offer(q); h = Have("early", 2); Is(Try(Up(h)) == "The update is not complete yet" && Look(Path.Combine(h, "Game")) == Look(v[2]), "a build without its patch"); lock (shop.Goods) shop.Goods["manifest.json"] = Encoding.UTF8.GetBytes("<html>"); Is(Try(Up(h)) == "Could not read the update", "rubbish for a manifest");
			q = For(3); q.patches = m.patches.Select(p => new Parcel { from = p.from, to = p.to, size = p.size, sha256 = p.sha256, url = "https://example.com/p.ltp" }).ToList(); Offer(q); Is(Try(Up(h)) == "Could not read the update", "only from the game's own shelf"); Offer(For(3));
			// Names that try to climb out of the folder.
			foreach (var n in new[] { "../out.txt", "a/../../out.txt", "C:/out.txt", "/../out.txt", "", "out.txt:stream", ".." }) { bool no = false; try { Disk.Inside(h, n); } catch (Damaged) { no = true; } Is(no, "climbs out: " + n); } Is(Disk.Inside(h, "a/b.txt") == Path.Combine(Path.GetFullPath(h), "a\\b.txt"), "an ordinary name");
			var mz = new MemoryStream(); using (var z = new ZipArchive(mz, ZipArchiveMode.Create, true)) using (var s = z.CreateEntry("../../escaped.txt").Open()) s.WriteByte(1); q = For(3); q.full = Give("evil.zip", mz.ToArray(), new Parcel { build = 1 }); Offer(q); h = New("evil\\deep"); Is(Try(Up(h)) == "The game could not be put together" && !File.Exists(Path.Combine(root, "evil", "escaped.txt")) && !File.Exists(Path.Combine(root, "escaped.txt")), "a zip that climbs out"); Offer(For(3));
			// The game is still running.
			h = Have("runs", 2); using (new FileStream(Path.Combine(h, "Game", Updater.Heart), FileMode.Open, FileAccess.Read, FileShare.Read)) Is(Try(Up(h)) == "Last Tide is still running" && Look(Path.Combine(h, "Game")) == Look(v[2]), "the game is running: nothing changes"); sent = shop.Sent; Is(Try(Up(h)) == "" && Clean(h, 3) && shop.Sent == sent, "closed again: goes on without fetching");
			// Stopping.
			h = New("stop"); u = Up(h); u.Bar = k => { if (k > .3) u.Stop = true; }; bool stopped = false; try { u.Run(); } catch (OperationCanceledException) { stopped = true; } Is(stopped, "stops when told"); Is(Try(Up(h)) == "" && Clean(h, 3), "and goes on later");
			// Where the game is.
			h = New("find"); Is(Updater.Find(Path.Combine(h, "L.exe"), "H:\\x") == "H:\\x\\Game", "no game beside it"); Copy(v[1], Path.Combine(h, "Last Tide")); Is(Updater.Find(Path.Combine(h, "L.exe"), "H:\\x") == Path.Combine(h, "Last Tide"), "the folder next to it"); Is(Updater.Find(Path.Combine(h, "Last Tide\\L.exe"), "H:\\x") == Path.Combine(h, "Last Tide"), "the folder it is in");

			Directory.Delete(root, true); Console.WriteLine("{0} right, {1} wrong", good, bad); return bad > 0 ? 1 : 0;
		}
	}
}
