Option Explicit
' SolidWorks 2025 parametric script for Case 04: multi-step industrial controller enclosure
' Pure ASCII UTF-8 (safe for cscript //nologo on Windows SolidWorks 2025 SP3.0)
' Usage:
'   1. Open SolidWorks 2025 manually
'   2. Run: cscript //nologo tools\sw2025_export_case04_shell.vbs [out_dir]

Dim sw, model, tmpl, sk, fm, feat, fso, logf, outDir, sldPath, stepPath
Dim args, W, H, totalH, wall

Set fso = CreateObject("Scripting.FileSystemObject")
Set args = WScript.Arguments
If args.Count >= 1 Then
  outDir = args(0)
Else
  outDir = fso.GetAbsolutePathName("tests\cases\case04_multistep_industrial")
End If
If Not fso.FolderExists(outDir) Then fso.CreateFolder(outDir)

Set logf = fso.OpenTextFile(outDir & "\sw2025_build.log", 2, True, 0)
On Error Resume Next

Set sw = GetObject(, "SldWorks.Application")
If Err.Number <> 0 Then
  logf.WriteLine "ERROR: SolidWorks 2025 is not running (" & Err.Description & ")"
  logf.Close
  WScript.Echo "Please start SolidWorks 2025 first, then re-run this script."
  WScript.Quit 2
End If

tmpl = sw.GetUserPreferenceStringValue(8)
If tmpl = "" Or Not fso.FileExists(tmpl) Then
  tmpl = "C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2025\templates\gb_part.prtdot"
End If
logf.WriteLine "template=" & tmpl

Set model = sw.NewDocument(tmpl, 0, 0, 0)
If model Is Nothing Then
  logf.WriteLine "ERROR: NewDocument failed"
  logf.Close
  WScript.Quit 4
End If

' Outer shell footprint (meters): 81mm x 59mm x 22mm matching Case 04 cavity (76 x 54 mm + 2.5mm wall)
' Note: This VBScript uses the verified CreateLine + CreateCircleByRadius + FeatureExtrusion3 pattern
' to create the 8-vertex outer profile with 4 M3 mounting holes (matching Case 04 hole coordinates).
' For the complete hollow dual-step cavity (LOW_Z_1=3.5mm, LOW_Z_2=6.5mm), open input_industrial_shell.step
' directly in SolidWorks 2025 (File -> Open -> STEP) and save as SLDPRT.
W = 0.081
H = 0.059
totalH = 0.022
wall = 0.0025

model.ClearSelection2 True
Set sk = model.SketchManager
sk.InsertSketch True
' Outer 8-vertex notched contour (origin shifted by -2.5mm, -2.5mm)
sk.CreateLine -0.0025, -0.0025, 0,  0.0785, -0.0025, 0
sk.CreateLine  0.0785, -0.0025, 0,  0.0785,  0.0365, 0
sk.CreateLine  0.0785,  0.0365, 0,  0.0625,  0.0365, 0
sk.CreateLine  0.0625,  0.0365, 0,  0.0625,  0.0565, 0
sk.CreateLine  0.0625,  0.0565, 0,  0.0145,  0.0565, 0
sk.CreateLine  0.0145,  0.0565, 0,  0.0145,  0.0365, 0
sk.CreateLine  0.0145,  0.0365, 0, -0.0025,  0.0365, 0
sk.CreateLine -0.0025,  0.0365, 0, -0.0025, -0.0025, 0
' 4 M3 mounting holes (r = 1.5mm) matching Case 04: (4.5,4.5), (71.5,4.5), (21.5,49.5), (55.5,49.5)
sk.CreateCircleByRadius 0.0045, 0.0045, 0, 0.0015
sk.CreateCircleByRadius 0.0715, 0.0045, 0, 0.0015
sk.CreateCircleByRadius 0.0215, 0.0495, 0, 0.0015
sk.CreateCircleByRadius 0.0555, 0.0495, 0, 0.0015
sk.InsertSketch True

Set fm = model.FeatureManager
Set feat = fm.FeatureExtrusion3(True, False, False, 0, 0, totalH, 0, False, False, False, False, 0, 0, False, False, False, False, True, True, True, 0, 0, False)
If feat Is Nothing Then
  logf.WriteLine "WARN: outer extrusion failed"
Else
  logf.WriteLine "outer_extrude=" & feat.Name
End If

model.ViewZoomtofit2
sldPath = outDir & "\sw2025_industrial_shell.SLDPRT"
stepPath = outDir & "\sw2025_industrial_shell.STEP"
model.SaveAs sldPath
model.SaveAs stepPath
logf.WriteLine "sldprt_exists=" & fso.FileExists(sldPath)
logf.WriteLine "step_exists=" & fso.FileExists(stepPath)
logf.WriteLine "DONE"
logf.Close
WScript.Echo "Exported: " & stepPath
