// Runs many small shaders through Microsoft's compiler, the one Unreal uses.   dxc lib/libdxcompiler.so list.txt     (each line of the list: a file, a target such as ps_6_6)
// clang++ -std=c++20 -O1 -fms-extensions -I<folder with dxcapi.h and WinAdapter.h> dxc.cpp -ldl -o dxc
#include "WinAdapter.h"
#include "dxcapi.h"
#include <dlfcn.h>
#include <atomic>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
int main(int n, char** a)
{
	void* lib = dlopen(a[1], RTLD_NOW); if (!lib) { puts(dlerror()); return 2; } auto make = (DxcCreateInstanceProc)dlsym(lib, "DxcCreateInstance"); struct Job { std::string file, kind, said; bool bad = false; }; std::vector<Job> jobs; std::ifstream list(a[2]); for (Job j; list >> j.file >> j.kind;) jobs.push_back(j);
	std::atomic<size_t> next{ 0 }; std::vector<std::thread> t;
	for (int k = 0; k < 4; k++) t.emplace_back([&]
	{
		CComPtr<IDxcCompiler3> c; if (FAILED(make(CLSID_DxcCompiler, __uuidof(IDxcCompiler3), (void**)&c))) { puts("no compiler"); exit(2); }
		for (size_t i; (i = next++) < jobs.size();)
		{
			Job& j = jobs[i]; std::ifstream f(j.file); std::stringstream s; s << f.rdbuf(); const std::string text = s.str(); const std::wstring kind(j.kind.begin(), j.kind.end()); DxcBuffer b{ text.data(), text.size(), DXC_CP_UTF8 }; LPCWSTR args[] = { L"-T", kind.c_str(), L"-E", L"main", L"-HV", L"2021", L"-Vd", L"-Wno-conversion" };
			CComPtr<IDxcResult> r; if (FAILED(c->Compile(&b, args, 8, nullptr, __uuidof(IDxcResult), (void**)&r))) { j.bad = true; j.said = "the compiler gave up"; continue; } HRESULT h = 0; r->GetStatus(&h); j.bad = FAILED(h); CComPtr<IDxcBlobUtf8> e; r->GetOutput(DXC_OUT_ERRORS, __uuidof(IDxcBlobUtf8), (void**)&e, nullptr); if (e && e->GetStringLength()) j.said = e->GetStringPointer();
		}
	});
	for (auto& q : t) q.join(); int bad = 0; for (Job& j : jobs) { bad += j.bad; printf("%s %s\n", j.bad ? "BAD" : "ok", j.file.c_str()); if (j.said.size()) printf("%s\n", j.said.c_str()); } printf("%zu shaders, %d refused\n", jobs.size(), bad); return bad != 0;
}
