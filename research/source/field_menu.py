# Field command and save messages. Addresses are file offsets, not virtual addresses.
labels={
0x3cc0:'道具',0x3cc8:'法术',0x3cd0:'装备',0x3cd8:'状态',0x3ce0:'丢弃',0x3ce8:'存档',0x3cf0:'金',0x3cf8:'枚',
0x3d08:'没有道具！',0x3d1c:'给谁？',0x3d28:'全员',0x3d8c:'很像！',0x3d9c:'变成了',0x3da8:'声音很好！',0x3dbc:'　重要道具！',
0x3dd4:'确定？',0x3de0:'丢弃！',0x3dec:'取消',0x3e2c:'武器',0x3e5c:'未装备武器！',0x3e88:'没有法术！',
0x3eb4:'未装备道具！',0x3ee0:'身体',0x3ee8:'身体未装备防具！',0x3f14:'头部',0x3f1c:'头部未装备防具！',0x3f48:'脚部',
0x3f78:'脚部未装备防具！',0x3fa4:'谁的？',0x3fb0:'←没有法术！',0x4050:'卸下装备',0x4068:'卸下装备！',
0x409c:'武器',0x40a4:'未装备',0x40b4:'没有法术',0x40c4:'脚部',0x40e4:'没有法术',0x40f8:'选择要卸下的装备',0x4178:'道具已满！',
0x41c0:'没有记忆卡！',0x41e0:'选择存档用的记忆卡',0x4204:'卡槽　１　（左侧）',0x4224:'卡槽　２　（右侧）',
0x4244:'请选择存档',0x4260:'存档１',0x426c:'无存档！',0x427c:'存档２',0x4288:'存档３',
0x4294:'记忆卡已满！',0x42b4:'无法存档',0x42d4:'正在存档！',0x42f0:'请稍候！',0x430c:'存档失败！',
0x4328:'请检查记忆卡',0x4344:'是否正常！',0x4360:'存档完成！',0x4378:'记忆卡未格式化',0x43a4:'是否格式化记忆卡？',
0x43d0:'是',0x43d8:'否'}
def records(exe):
    for a,s in labels.items():
        stop=a
        while exe[stop:stop+2]!=bytes(2):stop+=2
        src=exe[a:stop].decode('cp932')
        assert len(src)>=len(s) and len(src)<=26,(hex(a),src,s)
        yield dict(exe_offset=hex(a),source_text=src,render_path='kana_tile')

