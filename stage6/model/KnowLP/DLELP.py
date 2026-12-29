# coding: utf-8
# Learning Path Recommendation via Dynamic Knowledge Graph Generation and Concept Similarity Analysis

import time
started=time.perf_counter()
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




def train(env, Pre_agent, Sim_agent, Dif_agent, max_episode_num, batch_size, action_dim):

    th = 0.001
    difficult_levels = 10
    L_max_steps = args.steps


    data_path = B.folder/'dataRec'
    with open(data_path, 'r', encoding="utf-8") as f:
        datatxt = f.readlines()

    graph_path = B.graphs/'prerequisite2.json'
    with open(graph_path, 'r') as file:
        edges = json.load(file)

    Know_G = nx.DiGraph()
    Know_G.add_nodes_from(B.support)
    Know_G.add_edges_from(B.allowed(edges))
    Know_G1 = nx.DiGraph()
    Know_G1.add_edges_from(B.S)
 
    with open(B.folder/'concept_difficulty.json', 'r') as f:
        concept_difficulty = json.load(f)



    HGNN = hgnn(num_p=action_dim, num_c=action_dim, dp=action_dim//4, ddp=action_dim//4, dl=action_dim//4, ddl=action_dim-3*(action_dim//4), diff_lever=difficult_levels+2)

    dimkt = DIMKT(num_q=action_dim, num_c=action_dim, dropout=0.01, emb_size=action_dim, batch_size=40, num_steps=95,
                  difficult_levels=difficult_levels)


    frozen=torch.load(B.ckpt,map_location=device,weights_only=True)
    models={'hgnn':HGNN,'dimkt':dimkt}
    for name,agent in [('pre',Pre_agent),('sim',Sim_agent),('dif',Dif_agent)]:
        for label in ['actor','critic']:models[name+'_'+label]=getattr(agent,label)
    for name,net in models.items():
        net.load_state_dict(frozen[name])
        net.eval().requires_grad_(False)
    loaded=time.perf_counter()
    student_num = min(args.students,len(datatxt))
    # No upstream optimizer for HGNN/DIMKT. Keep seeded initialization and dropout.
    HGNN.requires_grad_(False)
    dimkt.requires_grad_(False)

    best_cal = None


    for episode in tqdm.tqdm(range(max_episode_num),desc="Apisode"):

        env.reset()

        best_ep = -1
        count_ep = 0
        init_e = 0
        final_e = 0
        for index in tqdm.tqdm(range(student_num), desc="Student"):

            tick=time.perf_counter()
            datalog = ast.literal_eval(datatxt[index])

            init_ques = [row[0] for row in datalog]
            init_ans = [row[1] for row in datalog]

            if set(init_ans) == {1}:
                last_zero_index = len(init_ans) - 1
            else:
                last_zero_index = len(init_ans) - 1 - init_ans[::-1].index(0)

            target = [init_ques[last_zero_index]]

            init_diff = [(concept_difficulty.get(str(concept), None) * difficult_levels) for concept in init_ques]

            init_q = torch.tensor(init_ques)
            init_q = init_q.unsqueeze(0).to(device)
            init_sd = torch.tensor(init_diff)
            init_sd = init_sd.unsqueeze(0).to(device).long()
            init_a = torch.tensor(init_ans)
            init_a = init_a.unsqueeze(0).to(device)

            init_qshft = [value + 1 for value in init_ques]
            init_qshft = torch.tensor(init_qshft)
            init_qshft = init_qshft.unsqueeze(0).to(device)

            init_sdshft = [value + 1 for value in init_diff]
            init_sdshft = torch.tensor(init_sdshft)
            init_sdshft = init_sdshft.unsqueeze(0).to(device).long()

            q = init_q
            c = init_q
            sd = init_sd
            qd = init_sd
            a = init_a

            qshft = init_qshft
            cshft = init_qshft

            sdshft = init_sdshft
            qdshft = init_sdshft


            KT = env.KT_model

            state = KT.forward_state(init_ques,init_ans)
            state_n = state[:, -1, :]

            state_n1 = state_n.cpu().detach().numpy()

            if state_n1[0][target[0]] > 0.5: init_e += 1
            env.begin_episode(datalog,target,state_n1[0])
            trace = dict(epoch=episode,index=index,**B.hist[index],history=datalog,target=target[0],initial=float(state_n1[0][target[0]]),steps=[],decisions=[])
            cycles = 0

            last_tor = 6 # demo
            last_prac_num = 5 # demo

            num_l = len(init_ques)



            q_embedding = HGNN(init_diff,init_ques,init_diff,init_ques)
            P_state = dimkt(q,c,sd,qd,a,qshft,cshft,sdshft,qdshft,q_embedding)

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
                    B.record(trace)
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

                    ques = Dif_agent.take_action(l_knows, P_state, init_diff)

                    next_P_state, observation, p_reward, done, init_ques1, init_ans1, q_diff = env.step_p(init_ques, init_ans, str(ques))


                    p_step_reward += p_reward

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
                q = torch.cat((q,torch.tensor([[ques]]).to(device)),dim=1)
                c = q
                sd  = torch.cat((sd,torch.tensor([[next_diff]]).to(device)),dim=1).long()
                qd = sd
                a = torch.cat((a,torch.tensor([[feedback]]).to(device)),dim=1)
                if ques == action_dim-1:
                    qshft = torch.cat((qshft, torch.tensor([[ques]]).to(device)), dim=1)
                else:
                    qshft = torch.cat((qshft,torch.tensor([[ques+1]]).to(device)),dim=1)
                cshft = qshft
                sdshft = torch.cat((sdshft,torch.tensor([[next_diff+1]]).to(device)),dim=1).long()
                qdshft = sdshft


                q_embedding = HGNN(init_diff, init_ques, init_diff, init_ques)
                L_state = dimkt(q, c, sd, qd, a, qshft, cshft, sdshft, qdshft, q_embedding)

                updated = KT.forward_state(init_ques,init_ans)[0,-1]
                step.update(kt_after=float(updated[ques]),target_after=float(updated[target[0]]))
                if len(lp) >= L_max_steps:
                    final_state = KT.forward_state(init_ques, init_ans)
                    final_state = final_state[:, -1, :]
                    if final_state[0][target[0]] > 0.5: final_e += 1

                    difference = [(final_state[0][j] - state_n[0][j]) / (1 - state_n[0][j]) for j in target]
                    if len(difference) == 0: continue
                    diff_state = sum(difference) / len(difference)

                    trace.update(ms=1000*(time.perf_counter()-tick),final=float(final_state[0][target[0]]),gain=float(diff_state),path=lp)
                    B.record(trace)
                    count_ep = count_ep + diff_state
                    mean_ep = count_ep / (index + 1)

                    if diff_state > best_ep: best_ep = diff_state

                    print("Episode: {}, Mean: {}, Best: {}".format(index + 1, mean_ep, best_ep))
                    break







                _, l_reward, _, _ = env.step_l()
                step.update(l_reward=float(l_reward),p_reward=float(p_reward))

                next_L_state = next_P_state

                last_tor = int(tolerance)
                last_prac_num = p_steps
        cal=(final_e-init_e)/(student_num-init_e) if student_num!=init_e else None
        print("---calculate--- is", cal if cal is not None else "NA")
        if cal is not None and (best_cal is None or cal > best_cal): best_cal=cal
        print("---best calculate--- is", best_cal if best_cal is not None else "NA")
    assert all(torch.equal(v,frozen[k][a]) for k,net in models.items() for a,v in net.state_dict().items())
    B.save(B.run/'runtime.json',dict(load_seconds=loaded-started,seconds=time.perf_counter()-loaded,updates=0))
    return best_cal




if __name__ == '__main__':
    env = KSSEnv(seed=10)
    state_dim = len(env.action_space.elements)
    action_dim = len(env.action_space.elements)
    hidden_dim = len(env.action_space.elements)
    actor_lr = 0.001
    critic_lr = 0.001
    gamma = 0.98

    lmbda = 0.95
    epochs = 10
    eps = 0.2


    max_episode_num = args.rounds
    batch_size = 128





    Pre_agent = PPO_Pre(state_dim, hidden_dim, action_dim, actor_lr, critic_lr,
                 lmbda, epochs, eps, gamma, device,batch_size)

    Sim_agent = PPO_Sim(state_dim, hidden_dim, action_dim, actor_lr, critic_lr,
                 lmbda, epochs, eps, gamma, device,batch_size)

    Dif_agent = ActorCritic(state_dim, hidden_dim, action_dim, actor_lr,
                        critic_lr, gamma, env.learning_item_base.knowledge2item, device,batch_size)




    rewards = train(env, Pre_agent, Sim_agent, Dif_agent, max_episode_num, batch_size,action_dim)

    print(rewards)



