import json,collections
SEGS=["天空＋CSM 陰影","地形陰影更新","GBuffer＋貼花＋局部光源陰影","AO","陰影遮罩（含角色陰影）","光源分塊＋tiled 光照","其他光照","前向／透明／水","SSR＋REBLUR 降噪","曝光＋運動向量","FSR 2.2","升頻後處理","Bloom＋調色＋輸出","UI"]
def segment(A):
    X=[i for i,a in enumerate(A) if a['t']=='dispatch']
    if len(X)==38: X=X[1:]          # 多出的那個在 CSM 之前
    if len(X)!=37: return None
    b=[0,X[0],X[2],X[5]-0,X[5],X[7],X[9],X[9],X[23],X[23],X[27],X[34],X[36]+1,None]
    # 邊界：segment k = [start_k, start_{k+1})
    starts=[0,X[0],X[2]-0,X[2],X[5],X[5],X[7],X[9],X[9],X[23],X[27],X[34],X[37-1]+1]
    # 精確定義
    S=[(0,X[0]),(X[0],X[1]+1),(X[1]+1,X[2]),(X[2],X[4]+1),(X[4]+1,X[5]),(X[5],X[6]+1),(X[6]+1,X[8]+1),(X[8]+1,X[9]),(X[9],X[22]+1),(X[22]+1,X[27]),(X[27],X[33]+1),(X[33]+1,X[36]+1)]
    tail=A[X[36]+1:]
    # UI：尾端連續的 draw/copy 交錯（draw 數 1）開始處
    k=len(tail); alt=0; ui_start=len(tail)
    i=len(tail)-1
    while i>0:
        if tail[i]['t'] in('draw','copy') and (tail[i]['b'] or 1)<=3: i-=1; continue
        break
    ui_start=i+1
    S.append((X[36]+1,X[36]+1+ui_start)); S.append((X[36]+1+ui_start,len(A)))
    res=[]
    for (a,b_) in S:
        seg=A[a:b_]
        res.append({"ms":sum(x['d'] for x in seg)/1e6,"draws":sum((x['b'] or 1) for x in seg if x['t']=='draw'),"disp":sum(1 for x in seg if x['t']=='dispatch'),"copy":sum(1 for x in seg if x['t']=='copy')})
    return res
out={}
for n in ["DEC09","15_04_19","15_08_22","15_16_51","15_24_28"]:
    R=json.load(open(f'aa/{n}.json')); frames=[]
    for f in R['frames']:
        A=[a for a in R['actions']['Default'] if f['start_ns']<=a['s']<f['end_ns']]
        r=segment(A); 
        if r: frames.append(r)
        else: print(n,'skip frame dispatches',sum(1 for a in A if a['t']=='dispatch'))
    avg=[{k:sum(fr[i][k] for fr in frames)/len(frames) for k in frames[0][i]} for i in range(len(SEGS))]
    cq=[]
    for f in R['frames']:
        cq.append(sum(a['d'] for a in R['actions'].get('Compute',[]) if f['start_ns']<=a['s']<f['end_ns'])/1e6)
    out[n]={"segs":avg,"nframes":len(frames),"async_ms":sum(cq)/len(cq)}
    print(n,len(frames),' | '.join(f"{SEGS[i]} {s['ms']:.2f}({s['draws']:.0f}d)" for i,s in enumerate(avg)),'async',round(sum(cq)/len(cq),2),'tot',round(sum(s['ms'] for s in avg),2))
json.dump({"segs":SEGS,"data":out},open('aa/segs.json','w'),ensure_ascii=False)
