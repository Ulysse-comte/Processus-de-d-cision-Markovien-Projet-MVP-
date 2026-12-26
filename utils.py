import copy
from mdp import MDP

def intersection(l1, l2):
    l = []
    for x in l1:
        if x in l2:
            l.append(x)
    return l

def without(l, B):
    res = []
    for x in l:
        if x not in B:
            res.append(x)
    return res

def parent(chaine, sommet, B):
    l = []
    for etat, _ in without(chaine.etat, B):
        for state in chaine.transitions[etat][''][0]:
            if state == sommet:
                l.append(etat)
    return l

def add(s,s1): #concatenaton d'ensemble
    l = list(s)
    l1 = list(s1)
    for i in l1:
        l.append(i)
    return set(l)

def lien_possible_vers_B(chaine,B):# liste de tous les etats qui mene a B sans passer par B
    s = {}
    for etat in B:
        s = add(s, set(parent(etat)))
    bool = False
    while bool == False:
        s1 = s
        for etat in s:
            s = add(s, set(parent(etat)))
        bool = (s1==s)
    s = add(s, set(B))
    return list(s)

def lien_possible_vers_B_sans_B(chaine, B):
    s = {}
    for etat in B:
        s = add(s, set(parent(etat)))
        bool = False
    while bool == False:
        s1 = s
        for etat in s:
            s = add(s, set(parent(etat)))
        bool = (s1==s)
    return list(s)

def somme(l):
    res = 0
    for i in l:
        res += i
    return res

def get_index_etat(chaine, etat):
    i = 0
    for state,reward in chaine.etats:
        if state == etat:
            return i
        i += 1
    return 0

def dico_etat_index(chaine): # res = [[S0,0],[S1,1], ...]
    return {chaine.etats[i][0]: i for i in range(len(chaine.etats))}

def mdp_vers_mc(mdp, adversaire):
    chaine = copy.copy(mdp)
    chaine.transitions = { etat :
                       {' ': mdp.transitions[etat][action]} 
                       for etat, action in adversaire.items() }
    return chaine