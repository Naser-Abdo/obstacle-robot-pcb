{ Adds silkscreen polarity marks (D1 cathode band, C3 "+", D2 "K", J1 "+"/"-")
  positioned relative to each part's pad 1 -> pad 2 direction. Run on SensorBoard.PcbDoc.
  RemovePolarityMarks deletes free top-overlay objects created by this script (tagged by size). }

Var Board : IPCB_Board;
    Ux, Uy : Double;      { unit vector pad1 -> pad2 }
    Ox, Oy : Integer;     { pad 1 location }
    Log : String;

Function FindPad(Des : String; PadName : String) : IPCB_Pad;
Var Comp : IPCB_Component; It : IPCB_GroupIterator; Obj : IPCB_Primitive;
Begin
    Result := Nil;
    Comp := Board.GetPcbComponentByRefDes(Des);
    If Comp = Nil Then Exit;
    It := Comp.GroupIterator_Create;
    It.AddFilter_ObjectSet(MkSet(ePadObject));
    Obj := It.FirstPCBObject;
    While Obj <> Nil Do
    Begin
        If Obj.Name = PadName Then Result := Obj;
        Obj := It.NextPCBObject;
    End;
    Comp.GroupIterator_Destroy(It);
End;

Function SetFrame(Des : String) : Boolean;
Var P1, P2 : IPCB_Pad; L : Double;
Begin
    Result := False;
    P1 := FindPad(Des, '1'); P2 := FindPad(Des, '2');
    If (P1 = Nil) Or (P2 = Nil) Then Begin Log := Log + Des + ': pads not found' + #13#10; Exit; End;
    Ox := P1.X; Oy := P1.Y;
    Ux := CoordToMMs(P2.X) - CoordToMMs(P1.X); Uy := CoordToMMs(P2.Y) - CoordToMMs(P1.Y);
    L := Sqrt(Ux * Ux + Uy * Uy); Ux := Ux / L; Uy := Uy / L;
    Log := Log + Format('%s pad1=(%.2f, %.2f) mm dir=(%.2f, %.2f)', [Des, CoordToMMs(Ox), CoordToMMs(Oy), Ux, Uy]) + #13#10;
    Result := True;
End;

{ local (u along pads, v to the left) in mm -> board coords }
Function LX(U, V : Double) : Integer; Begin Result := Ox + Round(MMsToCoord(1) * (U * Ux - V * Uy)); End;
Function LY(U, V : Double) : Integer; Begin Result := Oy + Round(MMsToCoord(1) * (U * Uy + V * Ux)); End;

Procedure AddText(S : String; U, V, H : Double);
Var T : IPCB_Text;
Begin
    T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    T.Layer := eTopOverlay;
    T.Size := MMsToCoord(H); T.Width := MMsToCoord(0.19);
    T.Text := S;
    T.XLocation := LX(U, V) - Round(MMsToCoord(H) * 0.35);   { centre the glyph on (U,V) }
    T.YLocation := LY(U, V) - Round(MMsToCoord(H) * 0.5);
    Board.AddPCBObject(T);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, T.I_ObjectAddress);
End;

Procedure AddLine(U1, V1, U2, V2, W : Double);
Var Tr : IPCB_Track;
Begin
    Tr := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
    Tr.Layer := eTopOverlay; Tr.Width := MMsToCoord(W);
    Tr.X1 := LX(U1, V1); Tr.Y1 := LY(U1, V1); Tr.X2 := LX(U2, V2); Tr.Y2 := LY(U2, V2);
    Board.AddPCBObject(Tr);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Tr.I_ObjectAddress);
End;

Procedure RemoveTagged;
Var It : IPCB_BoardIterator; Obj : IPCB_Primitive; L : TInterfaceList; i, n : Integer; W : Double;
Begin
    L := TInterfaceList.Create;
    It := Board.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject, eTrackObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessFree);
    Obj := It.FirstPCBObject;
    While Obj <> Nil Do
    Begin
        If Obj.ObjectId = eTextObject Then
        Begin
            W := CoordToMMs(Obj.Width);
            If ((Obj.Text = '+') Or (Obj.Text = '-') Or (Obj.Text = 'K')) And (W > 0.17) And (W < 0.20) Then L.Add(Obj);
        End
        Else
        Begin
            W := CoordToMMs(Obj.Width);
            If ((W > 0.59) And (W < 0.61)) Or ((W > 0.24) And (W < 0.26)) Then L.Add(Obj);
        End;
        Obj := It.NextPCBObject;
    End;
    Board.BoardIterator_Destroy(It);
    n := L.Count;
    For i := 0 To n - 1 Do Board.RemovePCBObject(L[i]);
    Log := Log + 'removed ' + IntToStr(n) + ' old mark objects' + #13#10;
End;

Procedure AddPolarityMarks;
Begin
    Board := PCBServer.GetCurrentPCBBoard;
    If Board = Nil Then Begin ShowMessage('Open SensorBoard.PcbDoc first'); Exit; End;
    Log := '';
    PCBServer.PreProcess;
    RemoveTagged;

    { D1 1N5819 (DO-41, pads 10.16 mm apart, 2.2 mm pads): pad 1 = cathode -> band next to pad 1 }
    If SetFrame('D1') Then
    Begin
        AddLine(2.0, -1.3, 2.0, 1.3, 0.6);
        AddLine(2.7, -1.3, 2.7, 1.3, 0.25);
    End;
    { C3 electrolytic (pads 2.5 mm apart): pad 1 = + ; "+" on the side away from pad 2 }
    If SetFrame('C3') Then AddText('+', -1.6, 1.6, 1.2);
    { D2 LED (pads 2.54 mm apart, square pad 1 = K) }
    If SetFrame('D2') Then AddText('K', -2.0, 1.4, 1.0);
    { J1 battery terminal (pads 5 mm apart): pad 1 = BAT+, pad 2 = BAT- }
    If SetFrame('J1') Then
    Begin
        AddText('+', 0, -3.0, 1.8);
        AddText('-', 5.0, -3.0, 1.8);
    End;

    PCBServer.PostProcess;
    Board.ViewManager_FullUpdate;
    ShowMessage(Log);
End;

{ ---- item 7: voltage-rail / function labels (tagged by text width 0.17 mm) ---- }
Procedure AddLabel(S : String; Xmm, Ymm, H : Double);
Var T : IPCB_Text;
Begin
    T := PCBServer.PCBObjectFactory(eTextObject, eNoDimension, eCreate_Default);
    T.Layer := eTopOverlay;
    T.Size := MMsToCoord(H); T.Width := MMsToCoord(0.17);
    T.Text := S;
    T.XLocation := MMsToCoord(Xmm); T.YLocation := MMsToCoord(Ymm);
    Board.AddPCBObject(T);
    PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, T.I_ObjectAddress);
End;

Procedure RemoveRailLabels;
Var It : IPCB_BoardIterator; Obj : IPCB_Primitive; L : TInterfaceList; i : Integer; W : Double;
Begin
    L := TInterfaceList.Create;
    It := Board.BoardIterator_Create;
    It.AddFilter_ObjectSet(MkSet(eTextObject, eTrackObject));
    It.AddFilter_LayerSet(MkSet(eTopOverlay));
    It.AddFilter_Method(eProcessFree);
    Obj := It.FirstPCBObject;
    While Obj <> Nil Do
    Begin
        W := CoordToMMs(Obj.Width);
        If (Obj.ObjectId = eTextObject) And (W > 0.165) And (W < 0.175) Then L.Add(Obj);
        If (Obj.ObjectId = eTrackObject) And (W > 0.69) And (W < 0.71) Then L.Add(Obj);
        Obj := It.NextPCBObject;
    End;
    Board.BoardIterator_Destroy(It);
    For i := 0 To L.Count - 1 Do Board.RemovePCBObject(L[i]);
    Log := Log + 'removed ' + IntToStr(L.Count) + ' old labels' + #13#10;
End;

Procedure AddRailLabels;
Var P1 : IPCB_Pad; Tr : IPCB_Track;
Begin
    Board := PCBServer.GetCurrentPCBBoard;
    If Board = Nil Then Begin ShowMessage('Open SensorBoard.PcbDoc first'); Exit; End;
    Log := '';
    PCBServer.PreProcess;
    RemoveRailLabels;

    { battery input rail, below the terminal block }
    AddLabel('VIN 9V', 13.0, 4.6, 1.0);
    { regulator pin functions = rails: pad1 VIN, pad2 GND, pad3 +5V (pads at x 57.7 / 60.3 / 62.8, y 14.6) }
    AddLabel('IN', 57.0, 16.4, 0.7);
    AddLabel('G', 59.9, 16.4, 0.7);
    AddLabel('5V', 62.1, 16.4, 0.7);
    { main power switch }
    AddLabel('POWER', 41.6, 10.4, 1.0);
    { pin-1 dot for the ATmega328P socket }
    P1 := FindPad('U1', '1');
    If P1 <> Nil Then
    Begin
        Tr := PCBServer.PCBObjectFactory(eTrackObject, eNoDimension, eCreate_Default);
        Tr.Layer := eTopOverlay; Tr.Width := MMsToCoord(0.7);
        Tr.X1 := P1.X - MMsToCoord(2.0); Tr.Y1 := P1.Y - MMsToCoord(2.6); Tr.X2 := Tr.X1; Tr.Y2 := Tr.Y1;
        Board.AddPCBObject(Tr);
        PCBServer.SendMessageToRobots(Board.I_ObjectAddress, c_Broadcast, PCBM_BoardRegisteration, Tr.I_ObjectAddress);
        Log := Log + Format('U1 pad1 at (%.2f, %.2f) mm', [CoordToMMs(P1.X), CoordToMMs(P1.Y)]) + #13#10;
    End;

    PCBServer.PostProcess;
    Board.ViewManager_FullUpdate;
    ShowMessage(Log);
End;
