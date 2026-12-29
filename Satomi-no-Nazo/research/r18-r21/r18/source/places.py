# EXE 0x3888, each location is six characters, shared with the BIOS card title.
place='里见城 冲之岛 努神殿 努圣地 山寺至圣地 山寺 竹林至山寺 竹林 彩虹道 索诺萨基山 村至山 部族村 乌哈林 河口村 河口 希村 中洲至村 中洲 岛至中洲 伊佐那岛 海上至岛 船内 伊佐那海上 海湾至海上 海湾 镇至海湾 蟹山 山中村 山道 千之藏 落地点 隐密村 城至村 风水瀑布 北山 沼至山 河童沼 城至沼 白滨名 关口 城至山口 冲之岛 城至岛 里见 时之门 海滨茶屋 海边小道 车站 泉源 温泉后 温泉 温泉入口 锯齿山 镇至山 城迹 塔特亚马纳 家至镇 自宅 海岸小道 海边'.split()
assert len(place)==60
bios=dict(zip('见冲岛圣桥诺萨乌内湾镇间隐风滨关时门边车站温后锯齿迹园亚马纳','見沖島聖橋諾薩烏内湾鎮間隠風浜関時門辺車駅温後鋸歯跡園亜馬納'))
def native_code(c):return int.from_bytes(bios.get(c,c).encode('cp932'),'big')

