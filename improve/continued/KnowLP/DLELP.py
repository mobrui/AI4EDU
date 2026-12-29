# coding: utf-8
# Learning Path Recommendation via Dynamic Knowledge Graph Generation and Concept Similarity Analysis

import gym
import networkx as nx
import torch
import tqdm
import numpy as np
import matplotlib.pyplot as plt
import sys
import json
import pandas as pd
from dkt import DKT
import bridge as B
from bridge import args, device


sys.path.append('../')
from KT import Agent_KT
from AC import ActorCritic,Data_P
from PPO_Pre import PPO_Pre,Data_L
from PPO_Sim import PPO_Sim
from EduSim.Envs.KSS import KSSEnv, KSSAgent, kss_train_eval
from HGNN import hgnn
from dimkt import DIMKT
import ast





def rollout(env,Pre_agent,Sim_agent,Dif_agent,row,L_max_steps,Know_G,Know_G1,training,choose):
    datalog=row["history"]
    th=0.001
    difficult_levels=10
    concept_difficulty=B.diff
    init_ques,init_ans=map(list,zip(*datalog))
    target=[next(k for k,y in reversed(datalog) if not y)]
    init_diff=[concept_difficulty[str(k)]*10 for k in init_ques]
    KT=env.KT_model
    state_n1=KT.forward_state(init_ques,init_ans)[:,-1,:].numpy()
    env.begin_episode(datalog,target,state_n1[0])
    trace=dict(uid=row['uid'],target=target[0],initial=float(state_n1[0][target[0]]),steps=[],decisions=[])
    cycles=0
    last_tor,last_prac_num=6,5
    P_state=yield (init_ques,init_ans)
    next_P_state = P_state
    L_state = P_state
    pre_state =  L_state


    l_steps = 0
    l_knows = []
    know = None
    pre_action = 1
    isin = 0
    ifcontinue = 0

    lp = []
    while True:
        cycles += 1
        if cycles > L_max_steps*8:
            print(trace)
            raise RuntimeError("upstream loop failed to progress")
        decision = dict(cycle=cycles,actions=[])
        trace['decisions'].append(decision)

        if pre_action == 1:
            know, tolerance, _ = Pre_agent.take_action(L_state,know,target,Know_G,k_hop=1,threshold=0.6,last_tor=last_tor,last_prac_num=last_prac_num)
            t_know = know
            decision['actions'].append(['pre',Pre_agent.anchor,Pre_agent.candidates,know])

        if len(lp) > 0:
            if (L_state[0][t_know] - pre_state[0][t_know]) <= th:
                if pre_action == 1:
                    pre_action = 0
                    t_know = know
                    # The original pops executed actions without rolling back histories.
                    if args.upstream_pop:
                        lp.pop()
                        l_knows.pop()
                know, tolerance = Sim_agent.take_action(L_state, know, Know_G1, threshold=0.5,last_tor=last_tor,last_prac_num=last_prac_num)
                decision['actions'].append(['sim',Sim_agent.anchor,Sim_agent.candidates,know])
                if know == t_know:
                    if isin == 1:
                        isin = 0
                        pre_action = 1
                        ifcontinue = 1
                    else:
                        isin = 1
            elif (L_state[0][t_know] - pre_state[0][t_know]) > th and pre_action == 0:
                pre_action = 1
                if isin == 1:
                    isin = 0
                    ifcontinue = 1
                else:
                    know = t_know
        if ifcontinue == 1:
            ifcontinue = 0
            continue


        l_knows.append(know)
        p_steps = 0
        p_step_reward = 0

        if len(lp)== L_max_steps-1:
            ques = target[0]
        else:

            p_steps += 1

            ques = choose(Dif_agent,l_knows,P_state,init_diff,lp,target[0])

            next_P_state, observation, p_reward, done, init_ques1, init_ans1, q_diff = env.step_p(init_ques, init_ans, str(ques))


            # A repeated skill is penalized only when an unseen alternative exists.
            raw_p=float(p_reward)
            penalty=0.
            if args.tag=='06' and training and ques in lp and any(k not in lp for k in l_knows):
                penalty=0.10 if lp[-1]==ques else 0.05
            p_reward=raw_p-penalty
            p_step_reward += p_reward
            if training: Dif_agent.store_transition(Data_P(P_state.cpu().detach().numpy(), int(ques), p_reward, next_P_state.cpu().detach().numpy(), done))

            P_state = next_P_state

        pre_state = L_state
        forced = len(lp)==L_max_steps-1
        lp.append(ques)
        feedback = int(state_n1[0][ques] > 0.5)
        est = float(KT.forward_state(init_ques,init_ans)[0,-1,ques])
        qid,difficulty,count=B.pick(ques,est)
        step=dict(cycle=cycles,skill=know,ac_candidates=l_knows.copy(),action=int(ques),qid=qid,item_error=difficulty,item_n=count,forced=forced,kt_before=est,answer=feedback,kss_observed=None if forced else int(observation[1]))
        trace['steps'].append(step)
        if concept_difficulty.get(str(ques), None) is None:
            next_diff = 0.5
        else:
            next_diff = concept_difficulty.get(str(ques), None)
        next_diff = next_diff * difficult_levels
        init_diff.append(next_diff)
        init_ques.append(ques)
        init_ans.append(feedback)

        if not forced:
            L_state = yield (init_ques,init_ans)
        updated = KT.forward_state(init_ques,init_ans)[0,-1]
        step.update(kt_after=float(updated[ques]),target_after=float(updated[target[0]]))
        if forced:
            trace.update(final=float(updated[target[0]]),path=lp)
            trace['gain']=(trace['final']-trace['initial'])/(1-trace['initial'])
            yield trace
            return
        _, l_reward, _, _ = env.step_l()
        step.update(raw_p=raw_p,penalty=penalty,raw_l=float(l_reward))
        l_reward-=penalty
        step.update(l_reward=float(l_reward),p_reward=float(p_reward))

        next_L_state = next_P_state
        if training: Pre_agent.store_transition(Data_L(L_state.cpu().detach().numpy(), int(know), l_reward, next_L_state.cpu().detach().numpy(), done))
        if training: Sim_agent.store_transition(Data_L(L_state.cpu().detach().numpy(), int(know), l_reward, next_L_state.cpu().detach().numpy(),done))

        last_tor = int(tolerance)
        last_prac_num = p_steps

if __name__ == '__main__':
    env = KSSEnv(seed=10)
    state_dim = len(env.action_space.elements)
    action_dim = len(env.action_space.elements)
    hidden_dim = len(env.action_space.elements)
    actor_lr = 0.0001
    critic_lr = 0.0001
    gamma = 0.98

    lmbda = 0.95
    epochs = 10
    eps = 0.2


    max_episode_num = args.rounds
    batch_size = 64





    Pre_agent = PPO_Pre(state_dim, hidden_dim, action_dim, actor_lr, critic_lr,
                 lmbda, epochs, eps, gamma, device,batch_size)

    Sim_agent = PPO_Sim(state_dim, hidden_dim, action_dim, actor_lr, critic_lr,
                 lmbda, epochs, eps, gamma, device,batch_size)

    Dif_agent = ActorCritic(state_dim, hidden_dim, action_dim, actor_lr,
                        critic_lr, gamma, env.learning_item_base.knowledge2item, device,batch_size)





    from rounds import run
    run(env,Pre_agent,Sim_agent,Dif_agent,rollout,hgnn,DIMKT)
