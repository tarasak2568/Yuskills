[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationFramework, System.Windows.Forms
$repo = Split-Path $PSScriptRoot -Parent
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$examples = @{
    'web-build' = 'สร้างหน้าเว็บร้านกาแฟ มีเมนู ราคา และปุ่มสั่งซื้อที่กดง่ายบนมือถือ'
    'web-design' = 'ออกแบบหน้าแรกของร้านกาแฟ 3 แนว ให้เปิดเทียบกันได้'
    'web-3d' = 'ทำหน้าแสดงเก้าอี้ 3 มิติ ให้ลูกค้าหมุนดูและเปลี่ยนสีไม้ได้'
    'web-decorate' = 'ปรับหน้าเมนูเดิมให้อ่านง่ายขึ้น และเน้นปุ่มสั่งซื้อบนมือถือ'
    'web-motion' = 'ให้การ์ดสินค้าค่อย ๆ ปรากฏเมื่อเลื่อนถึง'
    'web-qa' = 'ตรวจหน้าสินค้าบนมือถือว่าชื่อยาวบังราคาหรือปุ่มสั่งซื้อไหม'
    'web-seo' = 'ตรวจชื่อหน้าและคำอธิบายที่ซ้ำกันในโฟลเดอร์เว็บไซต์นี้'
    'web-traffic' = 'วางแผนเพิ่มคนเข้าหน้าเมนูร้านกาแฟจาก Facebook ภายใน 30 วัน'
    'adobe-graphic-design' = 'ออกแบบโปสเตอร์เปิดร้านกาแฟใน Illustrator แยกข้อความและภาพคนละเลเยอร์'
    'blender-model' = 'สร้างเก้าอี้ไม้เบาะสีเขียว สูง 45 ซม. แล้วเปิดให้ดูใน Blender'
    'ffmpeg-video' = 'ทำคลิปแนวตั้ง 15 วินาทีจากภาพร้านกาแฟ ใส่คำบรรยายภาษาไทยแล้วส่งเป็น MP4'
}

function Read-Skill($file) {
    $raw = [IO.File]::ReadAllText($file.FullName, $utf8)
    $heading = [regex]::Match($raw, '(?m)^#\s+([^\r\n]+)').Groups[1].Value.Trim()
    $description = [regex]::Match($raw, '(?m)^description:\s*([^\r\n]+)').Groups[1].Value.Trim()
    $name = $file.Directory.Name
    if (!$heading) { $heading = $name }
    [pscustomobject]@{
        Name = $name; Title = $heading; Description = $description; File = $file.FullName
        Original = $raw; Source = $raw; SourceDirty = $false
        Brief = ''; SavedBrief = ''; BriefFile = $null
    }
}

function Write-AtomicText($path, $value, $encoding) {
    $temp = Join-Path ([IO.Path]::GetDirectoryName($path)) ([IO.Path]::GetRandomFileName())
    try {
        [IO.File]::WriteAllText($temp, $value, $encoding)
        if ([IO.File]::Exists($path)) {
            # PowerShell 5 converts a null string argument into an empty path.
            [IO.File]::Replace($temp, $path, [System.Management.Automation.Language.NullString]::Value)
        } else { [IO.File]::Move($temp, $path) }
    } finally {
        if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
    }
}

function Update-Buttons {
    $skill = $state.Current
    $ui.Tabs.IsEnabled = $null -ne $skill
    $ready = $skill -and ![string]::IsNullOrWhiteSpace($skill.Brief)
    $ui.Copy.IsEnabled = $ready
    $ui.BriefHint.Visibility = if ($skill -and !$skill.Brief) { 'Visible' } else { 'Collapsed' }
    $ui.Launch.IsEnabled = $ready
    $ui.SaveSource.IsEnabled = $skill -and $skill.SourceDirty
    $ui.SourceLabel.Text = if ($skill) {
        if ($skill.SourceDirty) { 'SKILL.md  •  ยังไม่ได้บันทึก' } else { 'SKILL.md' }
    } else { '' }
}

function Show-Skill($skill) {
    $state.Loading = $true
    try {
        $state.Current = $skill
        if ($skill) {
            $ui.SkillTitle.Text = $skill.Title
            $ui.SkillTitle.ToolTip = $skill.Description
            $ui.SkillName.Text = $skill.Name
            $ui.BriefHint.Text = if ($examples.ContainsKey($skill.Name)) { 'เช่น ' + $examples[$skill.Name] } else { 'ระบุงานที่ต้องการ ไฟล์ที่ใช้ และผลลัพธ์ที่อยากได้' }
            $ui.Brief.Text = $skill.Brief
            $ui.Source.Text = $skill.Source
            $ui.Status.Text = if ($skill.Brief -cne $skill.SavedBrief) { 'บรีฟยังไม่ได้บันทึก' } else { 'พร้อมใช้งาน' }
        } else {
            $ui.SkillTitle.Text = 'ไม่พบสกิล'
            $ui.SkillTitle.ToolTip = $null
            $ui.SkillName.Text = $ui.Brief.Text = $ui.Source.Text = ''
            $ui.Status.Text = 'ลองค้นด้วยชื่อสกิลหรือคำอื่น'
        }
        Update-Buttons
    } finally { $state.Loading = $false }
}

function Update-Library {
    $previous = $state.Current
    $query = $ui.Search.Text.Trim()
    $state.Loading = $true
    try {
        $ui.Library.Items.Clear()
        foreach ($s in $skills) {
            if (("$($s.Name) $($s.Title) $($s.Description)").IndexOf($query, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                [void]$ui.Library.Items.Add($s)
            }
        }
        if ($previous -and $ui.Library.Items.Contains($previous)) { $ui.Library.SelectedItem = $previous }
        elseif ($ui.Library.Items.Count) { $ui.Library.SelectedIndex = 0 }
        $ui.LibraryCount.Text = "ค้นหาสกิล  ·  $($ui.Library.Items.Count)"
    } finally { $state.Loading = $false }
    Show-Skill $ui.Library.SelectedItem
}

function Get-BriefPrompt {
    $s = $state.Current
    "ใช้สกิล $($s.Name) ตามคู่มือในไฟล์ $($s.File)`r`nโฟลเดอร์งาน: $($state.Folder)`r`n`r`n$($s.Brief.Trim())"
}

function Copy-Brief {
    [Windows.Clipboard]::SetText((Get-BriefPrompt))
    $ui.Status.Text = 'คัดลอกแล้ว วางคำสั่งในแชตของผู้ช่วยเพื่อเริ่มงาน'
}

function Start-Assistant {
    Copy-Brief
    $name = $ui.Agent.SelectedItem
    $command = @(Get-Command -Name "$name.exe","$name.cmd","$name.bat" -CommandType Application -ErrorAction SilentlyContinue) | Select-Object -First 1
    if ($command) {
        Start-Process -FilePath $command.Source -WorkingDirectory $state.Folder
        $ui.Status.Text = "เปิด $name ในโฟลเดอร์งานแล้ว วางคำสั่งจากคลิปบอร์ดแล้วกด Enter"
    } elseif ($name -eq 'Codex' -and (Get-Command Get-StartApps -ErrorAction SilentlyContinue)) {
        $app = Get-StartApps | Where-Object Name -eq 'Codex' | Select-Object -First 1
        if ($app) {
            Start-Process explorer.exe -ArgumentList ('"shell:AppsFolder\' + $app.AppID + '"')
            $ui.Status.Text = 'เปิด Codex แล้ว เลือกโฟลเดอร์งานในแอปและวางคำสั่งจากคลิปบอร์ด'
        } else { $ui.Status.Text = 'คัดลอกแล้ว แต่ไม่พบ Codex บนเครื่อง เปิดแชตที่ใช้อยู่แล้ววางคำสั่งได้เลย' }
    } else { $ui.Status.Text = "คัดลอกแล้ว แต่ไม่พบ $name CLI ใน PATH วางคำสั่งในผู้ช่วยที่ใช้อยู่ได้เลย" }
}

function Save-Source {
    $s = $state.Current
    if (!$s -or !$s.SourceDirty) { return }
    $current = [IO.File]::ReadAllText($s.File, $utf8)
    if ($current -cne $s.Original) {
        $ui.Status.Text = 'ไฟล์บนดิสก์เปลี่ยนแล้ว คัดลอกฉบับแก้ไขไว้ แล้วเปิด Studio ใหม่เพื่อเทียบก่อนบันทึก'
        return
    }
    $bytes = [IO.File]::ReadAllBytes($s.File)
    $bom = $bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191
    $value = $s.Source
    if (!$current.Contains("`r`n")) { $value = $value.Replace("`r`n", "`n") }
    Write-AtomicText $s.File $value ([Text.UTF8Encoding]::new($bom))
    $fresh = Read-Skill (Get-Item -LiteralPath $s.File)
    $s.Original = $value
    $s.SourceDirty = $false
    $s.Title = $fresh.Title
    $s.Description = $fresh.Description
    Update-Library
    $ui.Status.Text = 'บันทึก SKILL.md ในชุด Yuskills นี้แล้ว'
}

function Save-Brief {
    $s = $state.Current
    $dialog = [Microsoft.Win32.SaveFileDialog]::new()
    $dialog.Filter = 'บรีฟภาษาไทย (*.txt)|*.txt|Markdown (*.md)|*.md'
    $dialog.InitialDirectory = $state.Folder
    $dialog.FileName = if ($s.BriefFile) { $s.BriefFile } else { "$($s.Name)-brief.txt" }
    if ($dialog.ShowDialog($window)) {
        Write-AtomicText $dialog.FileName $s.Brief $utf8
        $s.BriefFile = $dialog.FileName
        $s.SavedBrief = $s.Brief
        $ui.Status.Text = "บันทึกบรีฟแล้ว  $($s.BriefFile)"
    }
}

function Load-Brief {
    $s = $state.Current
    $dialog = [Microsoft.Win32.OpenFileDialog]::new()
    $dialog.Filter = 'บรีฟ (*.txt, *.md)|*.txt;*.md|ทุกไฟล์ (*.*)|*.*'
    $dialog.InitialDirectory = $state.Folder
    if (!$dialog.ShowDialog($window)) { return }
    $value = [IO.File]::ReadAllText($dialog.FileName, $utf8)
    if ($s.Brief -cne $s.SavedBrief -and
        [Windows.MessageBox]::Show($window,'แทนที่บรีฟที่ยังไม่ได้บันทึกด้วยไฟล์ที่เลือก?', 'เปิดบรีฟ', 'YesNo', 'Question', 'No') -ne 'Yes') { return }
    $ui.Brief.Text = $value
    $s.Brief = $s.SavedBrief = $ui.Brief.Text
    $s.BriefFile = $dialog.FileName
    $ui.Status.Text = "เปิดบรีฟแล้ว  $($s.BriefFile)"
}

function Invoke-Action([scriptblock]$action) {
    try { & $action } catch { $ui.Status.Text = "ทำรายการไม่สำเร็จ  $($_.Exception.GetBaseException().Message)" }
}

function Initialize-Studio {
    $xml = [xml][IO.File]::ReadAllText((Join-Path $PSScriptRoot 'window.xaml'), $utf8)
    $script:window = [Windows.Markup.XamlReader]::Load([Xml.XmlNodeReader]::new($xml))
    $script:ui = @{}
    foreach ($node in $xml.SelectNodes('//*[@*[local-name()="Name"]]')) {
        $key = $node.GetAttribute('Name', 'http://schemas.microsoft.com/winfx/2006/xaml')
        $ui[$key] = $window.FindName($key)
    }
    $script:state = @{Current = $null; Folder = $repo; Loading = $false}
    $script:skills = @(Get-ChildItem -LiteralPath $repo -Directory | Sort-Object Name | ForEach-Object {
        $path = Join-Path $_.FullName 'SKILL.md'
        if ([IO.File]::Exists($path)) { Read-Skill (Get-Item -LiteralPath $path) }
    })
    $ui.Library.DisplayMemberPath = 'Name'
    $ui.FolderPath.Text = $ui.FolderPath.ToolTip = $state.Folder
    foreach ($agentName in 'Codex','Claude','Gemini') { [void]$ui.Agent.Items.Add($agentName) }
    $ui.Agent.SelectedIndex = 0
    $ui.Search.Add_TextChanged({ Update-Library })
    $ui.Library.Add_SelectionChanged({ if (!$state.Loading) { Show-Skill $ui.Library.SelectedItem } })
    $ui.Brief.Add_TextChanged({
        if (!$state.Loading -and $state.Current) {
            $state.Current.Brief = $ui.Brief.Text
            $ui.Status.Text = if ($state.Current.Brief -cne $state.Current.SavedBrief) { 'บรีฟยังไม่ได้บันทึก' } else { 'พร้อมใช้งาน' }
            Update-Buttons
        }
    })
    $ui.Source.Add_TextChanged({
        if (!$state.Loading -and $state.Current) {
            $state.Current.Source = $ui.Source.Text
            $state.Current.SourceDirty = ($state.Current.Source.Replace("`r`n","`n") -cne $state.Current.Original.Replace("`r`n","`n"))
            Update-Buttons
        }
    })
    $ui.ChooseFolder.Add_Click({ Invoke-Action {
        $dialog = [Windows.Forms.FolderBrowserDialog]::new()
        try {
            $dialog.Description = 'เลือกโฟลเดอร์สำหรับทำงานกับผู้ช่วย'
            $dialog.SelectedPath = $state.Folder
            if ($dialog.ShowDialog() -eq 'OK') {
                $state.Folder = $ui.FolderPath.Text = $ui.FolderPath.ToolTip = $dialog.SelectedPath
            }
        } finally { $dialog.Dispose() }
    } })
    $ui.SaveBrief.Add_Click({ Invoke-Action { Save-Brief } })
    $ui.LoadBrief.Add_Click({ Invoke-Action { Load-Brief } })
    $ui.SaveSource.Add_Click({ Invoke-Action { Save-Source } })
    $ui.Copy.Add_Click({ Invoke-Action { Copy-Brief } })
    $ui.Launch.Add_Click({ Invoke-Action { Start-Assistant } })
    $window.Add_PreviewKeyDown({ param($sender, $e)
        if ([Windows.Input.Keyboard]::Modifiers -eq 'Control') {
            if ($e.Key -eq 'F') { [void]$ui.Search.Focus(); $ui.Search.SelectAll(); $e.Handled = $true }
            if ($e.Key -eq 'S' -and $state.Current) {
                Invoke-Action { if ($ui.Tabs.SelectedIndex -eq 1) { Save-Source } else { Save-Brief } }
                $e.Handled = $true
            }
        }
    })
    $window.Add_Closing({ param($sender,$e)
        $dirty = @($skills | Where-Object { $_.SourceDirty -or $_.Brief -cne $_.SavedBrief })
        if ($dirty.Count) {
            $message = "ยังมีงานที่ไม่ได้บันทึกใน $($dirty.Name -join ', ')`nปิดและทิ้งการเปลี่ยนแปลง?"
            $e.Cancel = [Windows.MessageBox]::Show($window,$message,'Yuskills Studio','YesNo','Question','No') -ne 'Yes'
        }
    })
    Update-Library
}

if ($MyInvocation.InvocationName -ne '.') {
    try { Initialize-Studio; [void]$window.ShowDialog() }
    catch { [void][Windows.MessageBox]::Show($_.Exception.GetBaseException().Message,'เปิด Yuskills Studio ไม่สำเร็จ') }
}
