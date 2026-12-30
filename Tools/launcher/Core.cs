// What the launcher does, without its window: finds out what the newest build is, fetches what is missing, checks it, and only then puts it in place.
// Nothing in the game's folder changes until every new file is finished and checked. If the power goes while they are being put in place, the next start carries on.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Reflection;
using System.Runtime.Versioning;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

[assembly: TargetFramework(".NETFramework,Version=v4.8", FrameworkDisplayName = ".NET Framework 4.8")] // lets Windows pick the newest kind of secure connection
[assembly: AssemblyTitle("Last Tide")]
[assembly: AssemblyProduct("Last Tide")]
[assembly: AssemblyVersion("1.0.0.0")]

namespace LastTide
{
	// Something the player should read, in two lines.
	public sealed class Oops : Exception { public readonly string More; public Oops(string title, string more) : base(title) { More = more; } }
	// What is on this computer is not what it should be. The cure is to fetch the whole game again.
	public sealed class Damaged : Exception { public Damaged(string why) : base(why) { } }

	public sealed class FileNote { public string path; public long size; public string sha256; }
	public sealed class Parcel { public int build, from, to, version; public string url, sha256; public long size; }
	public sealed class Manifest
	{
		public string game, note; public int build; public Parcel launcher, full; public List<Parcel> patches; public List<FileNote> files;
		public static Manifest Read(string text)
		{
			Manifest m = null; try { m = new JavaScriptSerializer { MaxJsonLength = 1 << 26 }.Deserialize<Manifest>(text); } catch (Exception) { }
			if (m == null || m.game != "last-tide-unreal" || m.build < 1 || m.full == null || m.files == null || m.files.Count == 0) throw new Oops("Could not read the update", "Try again in a minute.");
			if (m.patches == null) m.patches = new List<Parcel>();
			return m;
		}
	}
	// What is inside a patch, or waiting to be put in place.
	public sealed class Change { public string path, how, sha256; public long size; public int n; } // how: "new", "diff" or "gone"
	public sealed class Plan { public int from, to; public List<Change> files = new List<Change>(); }

	public static class Disk
	{
		public static string Json(object o) { return new JavaScriptSerializer { MaxJsonLength = 1 << 26 }.Serialize(o); }
		public static T Json<T>(string s) { return new JavaScriptSerializer { MaxJsonLength = 1 << 26 }.Deserialize<T>(s); }
		public static string Hex(byte[] b) { var s = new StringBuilder(b.Length * 2); foreach (var x in b) s.Append(x.ToString("x2")); return s.ToString(); }
		public static string Hash(string file, Action<long> read = null)
		{
			using (var h = new SHA256Cng()) using (var f = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 16, FileOptions.SequentialScan))
			{
				var b = new byte[1 << 20]; int n; while ((n = f.Read(b, 0, b.Length)) > 0) { h.TransformBlock(b, 0, n, null, 0); if (read != null) read(n); }
				h.TransformFinalBlock(b, 0, 0); return Hex(h.Hash);
			}
		}
		// A name out of a download may only ever point inside the folder it is meant for.
		public static string Inside(string folder, string name)
		{
			var root = Path.GetFullPath(folder).TrimEnd('\\') + "\\"; string full = null;
			if (!string.IsNullOrEmpty(name) && name.IndexOf(':') < 0) try { full = Path.GetFullPath(Path.Combine(root, name.Replace('/', '\\'))); } catch (Exception) { }
			if (full == null || !full.StartsWith(root, StringComparison.OrdinalIgnoreCase) || full.Length == root.Length) throw new Damaged("a name that leads outside the folder: " + name);
			return full;
		}
		public static void WriteWhole(string file, string text) { var t = file + ".tmp"; File.WriteAllText(t, text); using (var f = new FileStream(t, FileMode.Open, FileAccess.ReadWrite)) f.Flush(true); if (File.Exists(file)) File.Delete(file); File.Move(t, file); }
		// Virus scanners hold on to a new file for a moment. Give them one.
		public static void Patiently(Action a) { for (int i = 0; ; i++) try { a(); return; } catch (Exception e) when (i < 12 && (e is IOException || e is UnauthorizedAccessException)) { Thread.Sleep(60 + i * 40); } }
		public static void Drop(string file) { if (File.Exists(file)) { File.SetAttributes(file, FileAttributes.Normal); File.Delete(file); } }
	}

	// A changed file is stored as what to take over from the old one. Steps: 0 = as it was, 1 = as it was plus a small difference for each byte, 2 = all new.
	public static class Diff
	{
		public static void Apply(string old, Stream steps, Stream plus, Stream fresh, Stream to)
		{
			var a = new byte[1 << 18]; var b = new byte[1 << 18];
			using (var r = new BinaryReader(steps)) using (var o = new FileStream(old, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 18))
				for (; ; )
				{
					int kind = r.ReadByte(); if (kind == 255) return;
					if (kind > 2) throw new Damaged("an unknown step in the patch");
					long at = kind == 2 ? 0 : r.ReadInt64(), n = r.ReadInt64(); if (n < 0 || at < 0 || (kind < 2 && at + n > o.Length)) throw new Damaged("the old file is not the one the patch is for");
					if (kind < 2 && o.Position != at) o.Position = at;
					while (n > 0)
					{
						int k = (int)Math.Min(n, a.Length); Fill(kind == 2 ? fresh : o, a, k);
						if (kind == 1) { Fill(plus, b, k); for (int i = 0; i < k; i++) a[i] += b[i]; }
						to.Write(a, 0, k); n -= k;
					}
				}
		}
		static void Fill(Stream s, byte[] b, int n) { int at = 0; while (at < n) { int k = s.Read(b, at, n - at); if (k <= 0) throw new Damaged("the patch ends too early"); at += k; } }
	}

	public sealed class Updater
	{
		public const int Version = 1; // raise this when the launcher itself changes: everyone's then replaces itself
		public const string Live = "https://raw.githubusercontent.com/Jelmz/last-tide/unreal-live/manifest.json", Shelf = "https://github.com/Jelmz/last-tide/releases/download/";
		public const string Exe = "Last Tide.exe", Heart = "LastTide\\Binaries\\Win64\\LastTide-Win64-Shipping.exe";

		public string Feed = Live, Home, Game;
		public Action<string, string> Say = delegate { }; public Action<double> Bar = delegate { }; public Action<string> Log = delegate { };
		public Action<string> Trip = delegate { }; // the tests pull the plug here
		public Manifest Newest; public volatile bool Stop; public bool Replaced; // Replaced: a newer launcher has been started, so this one should go
		public string Self; public string[] SelfArgs = new string[0];
		public int Patience = 4; public int Wait = 25000;

		string Downloads { get { return Path.Combine(Home, "Downloads"); } }
		string Desk { get { return Path.Combine(Game, ".update"); } } // where new files are made ready
		string Marker { get { return Path.Combine(Game, "build.json"); } }

		// The game may already be here, from a zip: beside the launcher, or in the folder next to it. Then only the difference has to be fetched.
		public static string Find(string self, string home)
		{
			var here = Path.GetDirectoryName(Path.GetFullPath(self));
			foreach (var d in new[] { here, Path.Combine(here, "Last Tide"), Path.Combine(Path.Combine(here, "Last Tide (Unreal test 1)"), "Last Tide"), Path.Combine(Path.Combine(here, "Last.Tide.Unreal.test.1"), "Last Tide") })
				if ((File.Exists(Path.Combine(d, Exe)) && File.Exists(Path.Combine(d, Heart))) || File.Exists(Path.Combine(d, ".update\\ready.json"))) return d;
			return Path.Combine(home, "Game");
		}

		public int Installed()
		{
			if (!File.Exists(Path.Combine(Game, Exe)) || !File.Exists(Path.Combine(Game, Heart))) return 0;
			if (!File.Exists(Marker)) return 1; // the first test had no marker yet
			try { return Math.Max(0, Convert.ToInt32(Disk.Json<Dictionary<string, object>>(File.ReadAllText(Marker))["build"])); } catch (Exception) { return 0; }
		}
		// The files the launcher put here itself. Only those may it ever take away again.
		List<string> Known() { try { return ((System.Collections.IEnumerable)Disk.Json<Dictionary<string, object>>(File.ReadAllText(Marker))["files"]).Cast<string>().ToList(); } catch (Exception) { return new List<string>(); } }
		public bool Whole(bool deep = false)
		{
			long all = Newest.files.Sum(f => f.size), at = 0;
			foreach (var f in Newest.files)
			{
				var i = new FileInfo(Disk.Inside(Game, f.path)); if (!i.Exists || i.Length != f.size) { Log("not as it should be: " + f.path); return false; }
				if (deep && Disk.Hash(i.FullName, n => { at += n; Bar((double)at / all); Halt(); }) != f.sha256) { Log("changed: " + f.path); return false; }
			}
			return true;
		}

		// Everything between opening the launcher and being allowed to enter the game. With deep, each file is read and checked as well.
		public void Run(bool deep = false)
		{
			Replaced = false; Newest = null; Bar(0); Directory.CreateDirectory(Downloads); Finish();
			Say("Checking for updates", ""); Newest = Manifest.Read(Ask(Feed + "?t=" + DateTime.UtcNow.Ticks));
			if (Newest.launcher != null && Newest.launcher.version > Version && Self != null) { Renew(Newest.launcher); return; }
			int have = Installed(); if (deep && have == Newest.build) Say("Checking the game files", "");
			if (have == Newest.build && !Whole(deep)) have = 0;
			for (int round = 0; have != Newest.build; round++)
			{
				if (round > 1) throw new Oops("The game could not be put together", "Try again. If it keeps happening, get the zip from GitHub instead.");
				try { have = Bring(have); if (!Whole()) { Log("not whole after the update"); have = 0; } }
				catch (Damaged e) { Log("starting over: " + e.Message); Tidy(); have = 0; }
			}
			if (Known().Count == 0) Disk.WriteWhole(Marker, Disk.Json(new { build = Newest.build, files = Newest.files.Select(f => f.path) }));
			Tidy(); Bar(1); Say("Up to date, build " + Newest.build, "");
		}
		public void Tidy() { foreach (var f in Directory.Exists(Downloads) ? Directory.GetFiles(Downloads) : new string[0]) try { Disk.Drop(f); } catch (Exception) { } }
		void Halt() { if (Stop) throw new OperationCanceledException(); }

		// The cheapest way from what is here to the newest build: small patches if they reach it, else the whole game first.
		public List<Parcel> Route(int have)
		{
			var cost = new Dictionary<int, long>(); var by = new Dictionary<int, Parcel>(); if (have > 0) cost[have] = 0;
			if (!cost.ContainsKey(Newest.full.build)) { cost[Newest.full.build] = Newest.full.size; by[Newest.full.build] = Newest.full; }
			for (int i = 0; i <= Newest.patches.Count; i++) foreach (var p in Newest.patches) { long c; if (cost.TryGetValue(p.from, out c) && (!cost.ContainsKey(p.to) || cost[p.to] > c + p.size)) { cost[p.to] = c + p.size; by[p.to] = p; } }
			if (!cost.ContainsKey(Newest.build)) throw new Oops("The update is not complete yet", "A new build is being published right now. Try again in a few minutes.");
			var way = new List<Parcel>(); for (int at = Newest.build; by.ContainsKey(at) && way.Count <= by.Count; at = by[at].from) { way.Insert(0, by[at]); if (by[at] == Newest.full) break; }
			return way;
		}
		int Bring(int have)
		{
			var way = Route(have); long all = way.Sum(p => p.size), before = 0; bool first = have == 0; int now = have;
			long room = way.Max(p => p.size) + Newest.files.Sum(f => f.size) * (way[0] == Newest.full && way.Count > 1 ? 2 : 1); Room(room);
			foreach (var p in way)
			{
				bool full = p == Newest.full; long at = before; var file = Fetch(p, first ? "Downloading the game" : "Downloading the update", at, all); before += p.size;
				Say(full ? "Unpacking the game" : "Preparing the update", ""); Bar(0); now = full ? Unpack(file, p.build) : Mend(file, p, now);
				Say("Putting it in place", ""); Finish(); Disk.Patiently(() => Disk.Drop(file));
			}
			return now;
		}
		void Room(long need)
		{
			foreach (var root in new[] { Path.GetPathRoot(Path.GetFullPath(Game)), Path.GetPathRoot(Path.GetFullPath(Home)) }.Distinct(StringComparer.OrdinalIgnoreCase))
			{
				long free; try { free = new DriveInfo(root).AvailableFreeSpace; } catch (Exception) { continue; }
				if (free < need) throw new Oops("There is not enough room on drive " + root.TrimEnd('\\'), string.Format("The update needs {0:0.0} GB free while it works, and there is {1:0.0} GB.", need / 1e9, free / 1e9));
			}
		}

		// ---- Fetching ----
		HttpWebRequest Call(string url)
		{
			var u = new Uri(url); bool test = Feed != Live && u.IsLoopback; if (!test && u.Scheme != "https") throw new Damaged("not a secure address: " + url);
			var r = (HttpWebRequest)WebRequest.Create(u); r.UserAgent = "LastTide-Launcher"; r.Timeout = Wait; r.ReadWriteTimeout = Wait; r.MaximumAutomaticRedirections = 8; return r;
		}
		string Ask(string url)
		{
			for (int i = 0; ; i++)
				try { using (var a = (HttpWebResponse)Call(url).GetResponse()) using (var s = new StreamReader(a.GetResponseStream(), Encoding.UTF8)) return s.ReadToEnd(); }
				catch (Exception e) when (e is WebException || e is IOException)
				{
					Log("asking: " + e.Message); if (i < 1) { Thread.Sleep(600); Halt(); continue; }
					var w = e as WebException; var h = w == null ? null : w.Response as HttpWebResponse;
					throw h == null ? new Oops("Could not check for updates", "The game only starts on the latest build. Check your internet connection and try again.") : new Oops("Could not check for updates", "GitHub answered with an error (" + (int)h.StatusCode + "). Try again in a minute.");
				}
		}
		public string Fetch(Parcel p, string what, long before, long all)
		{
			if (!(p.url.StartsWith(Shelf, StringComparison.Ordinal) || (Feed != Live && new Uri(p.url).IsLoopback)) || p.sha256 == null || p.sha256.Length != 64 || p.size <= 0) throw new Oops("Could not read the update", "Try again in a minute.");
			var file = Path.Combine(Downloads, p.sha256.Substring(0, 16)); var part = file + ".part"; Say(what, "");
			if (File.Exists(file) && new FileInfo(file).Length == p.size && Disk.Hash(file) == p.sha256) return file;
			if (File.Exists(part) && new FileInfo(part).Length > p.size) Disk.Drop(part);
			for (int bad = 0, miss = 0; ;)
			{
				long at = File.Exists(part) ? new FileInfo(part).Length : 0, start = at;
				try
				{
					if (at < p.size)
					{
						var r = Call(p.url); if (at > 0) r.AddRange(at);
						using (var a = (HttpWebResponse)r.GetResponse()) using (var s = a.GetResponseStream()) using (var f = new FileStream(part, FileMode.OpenOrCreate, FileAccess.Write, FileShare.Read, 1 << 16))
						{
							if (at > 0 && a.StatusCode != HttpStatusCode.PartialContent) at = start = 0; f.SetLength(at); f.Position = at;
							var b = new byte[1 << 17]; int n; var t = Stopwatch.StartNew(); long mark = at; double speed = 0, then = 0;
							while (at < p.size && (n = s.Read(b, 0, (int)Math.Min(b.Length, p.size - at))) > 0)
							{
								f.Write(b, 0, n); at += n; Halt(); double now = t.Elapsed.TotalSeconds;
								if (now - then >= .5) { double v = (at - mark) / (now - then); speed = speed == 0 ? v : speed + (v - speed) * .35; mark = at; then = now; }
								Bar((double)(before + at) / all); double left = speed > 0 ? (all - before - at) / speed : 0;
								Say(what, string.Format("{0:0} of {1:0} MB{2}{3}", (before + at) / 1e6, all / 1e6, speed > 0 ? string.Format("  ·  {0:0.0} MB a second", speed / 1e6) : "", speed <= 0 ? "" : left > 90 ? string.Format("  ·  {0:0} minutes left", left / 60) : left > 8 ? string.Format("  ·  {0:0} seconds left", left) : ""));
							}
						}
						if (at < p.size) throw new IOException("the line went quiet");
					}
					Say("Checking the download", ""); if (Disk.Hash(part, n => Halt()) == p.sha256) { Disk.Patiently(() => { Disk.Drop(file); File.Move(part, file); }); return file; }
					Log("a damaged download"); Disk.Drop(part); if (++bad > 1) throw new Oops("The download was damaged", "Try again. If a new build is being published right now, wait a minute first."); Say(what, "The download was damaged. Starting it again");
				}
				catch (Exception e) when (e is WebException || (e is IOException && !(e is FileNotFoundException)))
				{
					Log("fetching: " + e.Message); if (e.HResult == unchecked((int)0x80070070)) throw new Oops("The disk is full", "Make some room and try again.");
					var h = e is WebException ? ((WebException)e).Response as HttpWebResponse : null; if (h != null && (int)h.StatusCode == 416) Disk.Drop(part);
					if (h != null && (int)h.StatusCode == 404) throw new Oops("The update is not complete yet", "A new build is being published right now. Try again in a few minutes.");
					if (File.Exists(part) && new FileInfo(part).Length > start) miss = 0; // it did get further
					if (++miss >= Patience) throw new Oops("The download stopped", "Check your connection, then try again. It carries on where it stopped.");
					Say(what, "The connection dropped. Trying again"); for (int i = 0; i < 10 * miss; i++) { Halt(); Thread.Sleep(Wait < 5000 ? 5 : 150); }
				}
			}
		}

		// ---- Making the new files ready ----
		void Clear() { if (Directory.Exists(Desk)) Disk.Patiently(() => Directory.Delete(Desk, true)); Directory.CreateDirectory(Desk); try { File.SetAttributes(Desk, FileAttributes.Directory | FileAttributes.Hidden); } catch (Exception) { } }
		string Slot(int n) { return Path.Combine(Desk, n.ToString()); }
		int Unpack(string zip, int build)
		{
			Clear(); var plan = new Plan { to = build };
			using (var z = Zip(zip))
			{
				var es = z.Entries.Where(e => e.Name != "").ToList(); long all = es.Sum(e => e.Length), at = 0; var top = es.Count > 0 && es.All(e => e.FullName.StartsWith("Last Tide/")) ? "Last Tide/" : "";
				foreach (var e in es) { var name = e.FullName.Substring(top.Length); if (name == "build.json") continue; Disk.Inside(Game, name); var c = new Change { path = name, how = "new", size = e.Length, n = plan.files.Count }; using (var s = e.Open()) Put(s, c, n => { at += n; Bar((double)at / all); }); plan.files.Add(c); }
			}
			foreach (var n in Known().Except(plan.files.Select(c => c.path), StringComparer.OrdinalIgnoreCase).ToList()) plan.files.Add(new Change { path = n, how = "gone", n = plan.files.Count });
			Trip("unpacked"); Disk.WriteWhole(Path.Combine(Desk, "ready.json"), Disk.Json(plan)); return build;
		}
		ZipArchive Zip(string file) { try { return ZipFile.OpenRead(file); } catch (InvalidDataException) { throw new Damaged("not a zip"); } }
		void Put(Stream s, Change c, Action<long> wrote)
		{
			using (var h = new SHA256Cng()) using (var f = new FileStream(Slot(c.n), FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16))
			{
				var b = new byte[1 << 18]; int n; long at = 0; while ((n = s.Read(b, 0, b.Length)) > 0) { h.TransformBlock(b, 0, n, null, 0); f.Write(b, 0, n); at += n; wrote(n); Halt(); }
				h.TransformFinalBlock(b, 0, 0); if (at != c.size || (c.sha256 != null && Disk.Hex(h.Hash) != c.sha256)) throw new Damaged("does not add up: " + c.path); f.Flush(true);
			}
		}
		// Passes on what is written to it and keeps the sum, so a finished file does not have to be read again.
		sealed class Sum : Stream
		{
			public readonly SHA256 H = new SHA256Cng(); public long At; readonly Stream to; readonly Action<long> wrote; public Sum(Stream t, Action<long> w) { to = t; wrote = w; }
			public override void Write(byte[] b, int o, int n) { H.TransformBlock(b, o, n, null, 0); to.Write(b, o, n); At += n; wrote(n); }
			public override void Flush() { } public override bool CanRead { get { return false; } } public override bool CanSeek { get { return false; } } public override bool CanWrite { get { return true; } } public override long Length { get { return At; } }
			public override long Position { get { return At; } set { throw new NotSupportedException(); } } public override int Read(byte[] b, int o, int n) { throw new NotSupportedException(); } public override long Seek(long o, SeekOrigin w) { throw new NotSupportedException(); } public override void SetLength(long v) { throw new NotSupportedException(); }
		}
		int Mend(string zip, Parcel p, int have)
		{
			Clear(); Plan plan;
			using (var z = Zip(zip))
			{
				Func<string, Stream> open = n => { var e = z.GetEntry(n); if (e == null) throw new Damaged("missing from the patch: " + n); return e.Open(); };
				using (var s = new StreamReader(open("patch.json"))) plan = Disk.Json<Plan>(s.ReadToEnd()); if (plan.from != p.from || plan.to != p.to || have != p.from) throw new Damaged("a patch for another build");
				long all = Math.Max(1, plan.files.Sum(c => c.how == "gone" ? 0 : c.size)), at = 0; Action<long> wrote = n => { at += n; Bar((double)at / all); Halt(); }; int k = 0;
				foreach (var c in plan.files)
				{
					var target = Disk.Inside(Game, c.path); c.n = k++; if (c.how == "gone") continue; var e = c.n.ToString();
					if (c.how == "new") using (var s = open(e + ".new")) Put(s, c, wrote);
					else if (c.how == "diff")
					{
						if (!File.Exists(target)) throw new Damaged("missing: " + c.path);
						using (var f = new FileStream(Slot(c.n), FileMode.Create, FileAccess.Write, FileShare.None, 1 << 18)) using (var sum = new Sum(f, wrote)) using (var steps = open(e + ".steps")) using (var plus = open(e + ".plus")) using (var fresh = open(e + ".fresh"))
						{
							Diff.Apply(target, steps, plus, fresh, sum); sum.H.TransformFinalBlock(new byte[0], 0, 0); if (sum.At != c.size || Disk.Hex(sum.H.Hash) != c.sha256) throw new Damaged("does not add up: " + c.path); f.Flush(true);
						}
					}
					else throw new Damaged("an unknown kind of change");
				}
			}
			Trip("mended"); Disk.WriteWhole(Path.Combine(Desk, "ready.json"), Disk.Json(plan)); return plan.to;
		}

		// ---- Putting them in place ----
		// Also the first thing a start does: if the last one was cut off in the middle, it goes on from there. Doing any part of it twice does no harm.
		public void Finish()
		{
			var ready = Path.Combine(Desk, "ready.json"); if (!File.Exists(ready)) { if (Directory.Exists(Desk)) try { Directory.Delete(Desk, true); } catch (Exception) { } return; }
			Plan plan = null; try { plan = Disk.Json<Plan>(File.ReadAllText(ready)); } catch (Exception) { } if (plan == null || plan.to < 1) { Clear(); return; }
			foreach (var c in plan.files) // the game must not be running
			{
				var t = Disk.Inside(Game, c.path); if (!File.Exists(t) || !(c.path.EndsWith(".exe", StringComparison.OrdinalIgnoreCase) || c.path.EndsWith(".ucas", StringComparison.OrdinalIgnoreCase) || c.path.EndsWith(".pak", StringComparison.OrdinalIgnoreCase))) continue;
				for (int i = 0; ; i++) try { File.SetAttributes(t, FileAttributes.Normal); using (new FileStream(t, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) break; }
					catch (Exception e) when (e is IOException || e is UnauthorizedAccessException)
					{
						if (i == 0) Say("Waiting for the game to close", ""); if (i >= (Wait < 5000 ? 5 : 100)) throw new Oops("Last Tide is still running", "Close the game, then try again."); Halt(); Thread.Sleep(Wait < 5000 ? 5 : 200);
					}
			}
			try
			{
				Disk.Drop(Marker); // from here until the end this is no build at all
				foreach (var c in plan.files)
				{
					var t = Disk.Inside(Game, c.path); var from = Slot(c.n); Trip("placing");
					if (c.how == "gone") Disk.Patiently(() => Disk.Drop(t));
					else if (File.Exists(from)) { Directory.CreateDirectory(Path.GetDirectoryName(t)); Disk.Patiently(() => { Disk.Drop(t); File.Move(from, t); }); }
				}
				Trip("placed"); Disk.WriteWhole(Marker, "{\"build\":" + plan.to + "}"); Trip("marked"); Disk.Patiently(() => { Disk.Drop(ready); Directory.Delete(Desk, true); });
			}
			catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { Log("placing: " + e.Message); throw new Oops("The game files could not be replaced", "Close Last Tide and anything that may be holding on to its folder, then try again."); }
		}

		// ---- The launcher itself ----
		// Windows lets a running program be renamed but not overwritten: step aside, put the new one in place, start it.
		void Renew(Parcel p)
		{
			var file = Fetch(p, "Updating the launcher", 0, p.size); var old = Self + ".old";
			try { Disk.Patiently(() => Disk.Drop(old)); File.Move(Self, old); try { File.Copy(file, Self); } catch (Exception) { Disk.Drop(Self); File.Move(old, Self); throw; } }
			catch (Exception e) when (e is IOException || e is UnauthorizedAccessException) { Log("renewing: " + e.Message); throw new Oops("The launcher could not update itself", "Move it to a folder you can write to, such as your Desktop, or download it again from GitHub."); }
			Tidy(); Log("the launcher updated itself"); Process.Start(new ProcessStartInfo(Self, string.Join(" ", SelfArgs.Select(Quote))) { UseShellExecute = false }); Replaced = true;
		}
		public static void Sweep(string self) { for (int i = 0; i < 20 && File.Exists(self + ".old"); i++) try { Disk.Drop(self + ".old"); } catch (Exception) { Thread.Sleep(100); } }
		public static string Quote(string s) { return s.IndexOfAny(new[] { ' ', '\t', '"' }) < 0 && s != "" ? s : "\"" + s.Replace("\"", "") + "\""; }

		public Process Start(string more = "")
		{
			var exe = Path.Combine(Game, Exe); if (!File.Exists(exe)) throw new Oops("The game is not there any more", "Try again to fetch it afresh.");
			return Process.Start(new ProcessStartInfo(exe, ((Self == null ? "" : "\"-ltlauncher=" + Self.Replace('\\', '/') + "\" ") + more).Trim()) { UseShellExecute = false, WorkingDirectory = Game });
		}
	}
}
