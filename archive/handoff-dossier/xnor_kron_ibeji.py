import numpy as np
def xk(A,B):  # XNOR-Kronecker: parent 1 places B, parent 0 places NOT B
    return np.block([[B if a else 1-B for a in row] for row in A])
seeds={'V1 (Ogbe,Oyeku,Iwori,Odi)':np.array([[0,0,0,0],[1,1,1,1],[1,0,0,1],[0,1,1,0]]),
'V2 (Irosun,Owonrin,Obara,Okanran)':np.array([[0,0,1,1],[1,1,0,0],[0,1,1,1],[1,1,1,0]]),
'V3 (Otura,Irete,Ose,Ofun)':np.array([[0,1,0,0],[0,0,1,0],[0,1,0,1],[1,0,1,0]])}
def stats(M):
    rows={tuple(r) for r in M}
    paired=sum(tuple(1-np.array(r)) in rows for r in rows)
    cols={tuple(c) for c in M.T}
    cpaired=sum(tuple(1-np.array(c)) in cols for c in cols)
    return len(rows),paired,len(cols),cpaired,M.mean()
for name,S in seeds.items():
    print('==',name)
    M=S
    for g in range(4):
        u,p,uc,pc,d=stats(M)
        print(f' gen{g} {M.shape[0]}x{M.shape[1]}: unique rows {u}, with twin {p} ({p/u:.0%}) | cols {uc}, twin {pc} | density {d:.3f}')
        if g:  # self-similarity audit: every 4x4-block-grid tile is prev or NOT prev
            n=M.shape[0]//4; ok=all(np.array_equal(M[i*n:(i+1)*n,j*n:(j+1)*n],prev if S[i,j] else 1-prev) for i in range(4) for j in range(4))
            print('   blocks = parent or complement:',ok)
        prev=M; M=xk(M,S)
# associativity and squaring check
S=seeds['V1 (Ogbe,Oyeku,Iwori,Odi)']
a=xk(xk(S,S),S); b=xk(S,xk(S,S)); print('associative:',np.array_equal(a,b))
print('square route == linear route at 256:',np.array_equal(xk(xk(S,S),xk(S,S)),xk(xk(xk(S,S),S),S)))
