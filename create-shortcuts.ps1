$ErrorActionPreference = 'Stop'
# IShellLinkW preserves Unicode paths, including Vietnamese folder names.
if (-not ('MailDesk.Link' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;

namespace MailDesk {
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    class ShellLink {}

    [ComImport, Guid("000214F9-0000-0000-C000-000000000046"),
     InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IShellLinkW {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, IntPtr data, uint flags);
        void GetIDList(out IntPtr ptr);
        void SetIDList(IntPtr ptr);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetHotkey(out short key);
        void SetHotkey(short key);
        void GetShowCmd(out int cmd);
        void SetShowCmd(int cmd);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, out int index);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int index);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint reserved);
        void Resolve(IntPtr hwnd, uint flags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string path);
    }

    public static class Link {
        public static void Save(string path, string target, string args, string folder, string icon) {
            var link = (IShellLinkW)new ShellLink();
            link.SetPath(target);
            link.SetArguments(args);
            link.SetWorkingDirectory(folder);
            link.SetIconLocation(icon, 0);
            link.SetDescription("MailDesk");
            ((IPersistFile)link).Save(path, true);

            var saved = (IShellLinkW)new ShellLink();
            ((IPersistFile)saved).Load(path, 0);
            var file = new StringBuilder(32768);
            var work = new StringBuilder(32768);
            var command = new StringBuilder(32768);
            saved.GetPath(file, file.Capacity, IntPtr.Zero, 4);
            saved.GetWorkingDirectory(work, work.Capacity);
            saved.GetArguments(command, command.Capacity);
            if (!String.Equals(file.ToString(), target, StringComparison.OrdinalIgnoreCase)
                || !String.Equals(work.ToString(), folder, StringComparison.OrdinalIgnoreCase)
                || command.ToString() != args)
                throw new InvalidOperationException("Invalid shortcut: " + path);
        }
    }
}
'@
}
$exe = Join-Path $PSScriptRoot 'MailDesk.exe'
$python = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$main = Join-Path $PSScriptRoot 'main.py'

function New-MailDeskShortcut([string]$Name, [string]$Target, [string]$Arguments) {
    $path = Join-Path $PSScriptRoot $Name
    [MailDesk.Link]::Save($path, $Target, $Arguments, $PSScriptRoot, $exe)
    Write-Output "Created $path"
}

if (!(Test-Path -LiteralPath $exe -PathType Leaf)) {
    throw 'Missing MailDesk.exe. Run build.cmd first.'
}
New-MailDeskShortcut 'MailDesk.lnk' $exe ''
if ((Test-Path -LiteralPath $python -PathType Leaf) -and (Test-Path -LiteralPath $main -PathType Leaf)) {
    New-MailDeskShortcut 'MailDesk - Python.lnk' $python ('"' + $main + '"')
}
