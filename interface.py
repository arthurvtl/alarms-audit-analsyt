# interface.py
"""
Interface Tkinter aprimorada:
- Após escolher a usina, carrega dinamicamente os meses disponíveis do BD.
- Três modos de seleção:
  1) Mês único
  2) Intervalo entre meses DISPONÍVEIS (faltas são ignoradas naturalmente)
  3) Seleção múltipla de meses específicos (Listbox com multiselect)
- Filtro de severidade (Todas ou múltiplas)
- Gera PDF/XLSX/CSV apenas com meses existentes selecionados.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading

from consultas import listar_usinas, meses_disponiveis, tabelas_por_mes_labels, tabelas_por_intervalo_labels, buscar_alarmes, carregar_severidades
from tratamento_dados import parse_datas, calcular_duracao, enriquecer_severidade, adicionar_nome_usina
from analise import resumo_basico, serie_por_dia, distribuicao_por_severidade, top_equipamentos, top_tele_objetos, distribuicao_horaria
from graficos import grafico_tempo_por_dia, grafico_severidade, grafico_top_series, grafico_distribuicao_horaria
from relatorios import salvar_pdf_relatorio, salvar_xlsx_csv

ESTILO_AZUL = {
    "bg": "#FFFFFF",
    "fg": "#0b4f6c",
    "botao": "#1f77b4",
    "botao_fg": "#FFFFFF",
}

SEVERIDADES_OPCOES = [
    (1, "Crítica"),
    (2, "Alta"),
    (3, "Média"),
    (4, "Baixa"),
    (5, "Nao Apl."),
    (6, "Urgente"),
]

def iniciar_interface(engine):
    root = tk.Tk()
    root.title("Sistema de Relatórios de Alarmes")
    root.geometry("900x600")
    root.configure(bg=ESTILO_AZUL["bg"])

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    frame = tk.Frame(root, bg=ESTILO_AZUL["bg"])
    frame.pack(fill="both", expand=True, padx=20, pady=20)

    titulo = tk.Label(frame, text="SISTEMA DE RELATÓRIOS DE ALARMES", font=("Helvetica", 16, "bold"),
                      fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"])
    titulo.grid(row=0, column=0, columnspan=6, sticky="w", pady=(0, 10))

    # Usinas
    tk.Label(frame, text="Usina:", font=("Helvetica", 11), fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=1, column=0, sticky="w", pady=5)

    df_usinas = listar_usinas(engine)
    usinas_lista = df_usinas["name"].tolist()
    usina_var = tk.StringVar()
    combo_usina = ttk.Combobox(frame, textvariable=usina_var, values=usinas_lista, width=40)
    combo_usina.grid(row=1, column=1, columnspan=3, sticky="w")
    combo_usina.set("Selecione a usina...")

    # Modo de seleção
    tk.Label(frame, text="Seleção de período:", font=("Helvetica", 11, "bold"),
             fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=2, column=0, sticky="w", pady=(12, 0))
    modo_var = tk.StringVar(value="unico")
    rb1 = tk.Radiobutton(frame, text="Mês único", variable=modo_var, value="unico", bg=ESTILO_AZUL["bg"], fg=ESTILO_AZUL["fg"])
    rb2 = tk.Radiobutton(frame, text="Intervalo (entre meses disponíveis)", variable=modo_var, value="intervalo", bg=ESTILO_AZUL["bg"], fg=ESTILO_AZUL["fg"])
    rb3 = tk.Radiobutton(frame, text="Selecionar meses específicos", variable=modo_var, value="multiplos", bg=ESTILO_AZUL["bg"], fg=ESTILO_AZUL["fg"])
    rb1.grid(row=2, column=1, sticky="w", padx=(10,0))
    rb2.grid(row=2, column=2, sticky="w")
    rb3.grid(row=2, column=3, sticky="w")

    # Widgets de meses disponíveis
    tk.Label(frame, text="Meses disponíveis:", font=("Helvetica", 11),
             fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=3, column=0, sticky="w", pady=(10, 0))

    meses_disp_combo_var = tk.StringVar()
    meses_disp_combo = ttk.Combobox(frame, textvariable=meses_disp_combo_var, values=[], width=18, state="disabled")
    meses_disp_combo.grid(row=3, column=1, sticky="w", pady=(10, 0))

    # Intervalo: início e fim (ambos combos alimentados pelos meses disponíveis)
    tk.Label(frame, text="Início:", font=("Helvetica", 11), fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=3, column=2, sticky="e", pady=(10,0))
    ym_ini_var = tk.StringVar()
    combo_ini = ttk.Combobox(frame, textvariable=ym_ini_var, values=[], width=10, state="disabled")
    combo_ini.grid(row=3, column=3, sticky="w", pady=(10,0))

    tk.Label(frame, text="Fim:", font=("Helvetica", 11), fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=3, column=4, sticky="e", pady=(10,0))
    ym_fim_var = tk.StringVar()
    combo_fim = ttk.Combobox(frame, textvariable=ym_fim_var, values=[], width=10, state="disabled")
    combo_fim.grid(row=3, column=5, sticky="w", pady=(10,0))

    # Listbox para multi-seleção de meses específicos
    meses_listbox = tk.Listbox(frame, selectmode=tk.MULTIPLE, width=20, height=8, exportselection=False)
    meses_listbox.grid(row=4, column=1, sticky="w", pady=(10, 0))
    meses_listbox.config(state="disabled")

    # Severidade
    tk.Label(frame, text="Severidade:", font=("Helvetica", 11, "bold"),
             fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=5, column=0, sticky="w", pady=(15, 0))

    todas_var = tk.BooleanVar(value=True)
    chk_todas = tk.Checkbutton(frame, text="Todas", variable=todas_var, fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"])
    chk_todas.grid(row=5, column=1, sticky="w", pady=(15,0))

    sev_vars = {}
    col = 2
    for sid, nome in SEVERIDADES_OPCOES:
        v = tk.BooleanVar(value=False)
        sev_vars[sid] = v
        tk.Checkbutton(frame, text=nome, variable=v, fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=5, column=col, sticky="w", pady=(15,0))
        col += 1

    progresso = ttk.Progressbar(frame, orient="horizontal", length=600, mode="determinate")
    progresso.grid(row=7, column=0, columnspan=6, pady=(20, 0), sticky="w")

    status_var = tk.StringVar(value="Aguardando...")
    tk.Label(frame, textvariable=status_var, font=("Helvetica", 10), fg=ESTILO_AZUL["fg"], bg=ESTILO_AZUL["bg"]).grid(row=8, column=0, columnspan=6, sticky="w", pady=5)

    def atualizar_modos():
        m = modo_var.get()
        meses_disp_combo.config(state="readonly" if m == "unico" else "disabled")
        combo_ini.config(state="readonly" if m == "intervalo" else "disabled")
        combo_fim.config(state="readonly" if m == "intervalo" else "disabled")
        meses_listbox.config(state="normal" if m == "multiplos" else "disabled")

    rb1.config(command=atualizar_modos)
    rb2.config(command=atualizar_modos)
    rb3.config(command=atualizar_modos)

    def on_select_usina(event=None):
        # Carregar meses disponíveis da usina
        nome = usina_var.get()
        if not nome or nome == "Selecione a usina...":
            return
        row = df_usinas[df_usinas["name"] == nome]
        if row.empty:
            return
        usina_id = int(row.iloc[0]["id"])

        status_var.set("Carregando meses disponíveis...")
        root.update_idletasks()
        disp = meses_disponiveis(engine, usina_id)  # colunas: ym, ano, mes, tabela, ym_ord

        # Deduplicar e ordenar por ym_ord
        if disp.empty:
            meses = []
        else:
            disp = disp.sort_values("ym_ord").drop_duplicates(subset=["ym"], keep="first")
            meses = disp["ym"].tolist()

        # Limpar widgets antes de popular
        meses_disp_combo["values"] = ()
        combo_ini["values"] = ()
        combo_fim["values"] = ()
        meses_listbox.delete(0, tk.END)

        # Popular
        meses_disp_combo["values"] = meses
        combo_ini["values"] = meses
        combo_fim["values"] = meses
        for ym in meses:
            meses_listbox.insert(tk.END, ym)

        # Defaults
        if meses:
            meses_disp_combo_var.set(meses[-1])
            ym_ini_var.set(meses[0])
            ym_fim_var.set(meses[-1])

        atualizar_modos()
        status_var.set("Meses carregados.")

    combo_usina.bind("<<ComboboxSelected>>", on_select_usina)

    def toggle_todas():
        if todas_var.get():
            for v in sev_vars.values():
                v.set(False)
    chk_todas.config(command=toggle_todas)

    def on_gerar():
        try:
            usina_nome = usina_var.get()
            if not usina_nome or usina_nome == "Selecione a usina...":
                messagebox.showwarning("Atenção", "Selecione uma usina.")
                return
            row = df_usinas[df_usinas["name"] == usina_nome]
            usina_id = int(row.iloc[0]["id"])

            modo = modo_var.get()
            meses_selecionados = []

            if modo == "unico":
                ym = meses_disp_combo_var.get()
                if not ym:
                    messagebox.showwarning("Atenção", "Selecione um mês disponível.")
                    return
                meses_selecionados = [ym]

            elif modo == "intervalo":
                ym_i = ym_ini_var.get()
                ym_f = ym_fim_var.get()
                if not ym_i or not ym_f:
                    messagebox.showwarning("Atenção", "Selecione início e fim dentro dos meses disponíveis.")
                    return
                # Intervalo usará somente meses realmente existentes
                meses_selecionados = [ym_i, ym_f]

            else:  # multiplos
                sel = [meses_listbox.get(i) for i in meses_listbox.curselection()]
                sel = sorted(set(sel))
                if not sel:
                    messagebox.showwarning("Atenção", "Selecione pelo menos um mês.")
                    return
                meses_selecionados = sel

            # Severidades
            if todas_var.get():
                severidades_ids = None
            else:
                sel_sev = [sid for sid, var in sev_vars.items() if var.get()]
                severidades_ids = sel_sev if sel_sev else None

            t = threading.Thread(target=gerar_thread, args=(
                engine, usina_id, usina_nome,
                modo, meses_selecionados, severidades_ids,
                progresso, status_var
            ), daemon=True)
            t.start()

        except Exception as e:
            messagebox.showerror("Erro", str(e))

    btn = tk.Button(frame, text="GERAR RELATÓRIO", bg=ESTILO_AZUL["botao"], fg=ESTILO_AZUL["botao_fg"],
                    font=("Helvetica", 12, "bold"), padx=12, pady=6, command=on_gerar)
    btn.grid(row=6, column=0, columnspan=2, sticky="w", pady=(20, 0))

    root.mainloop()

def gerar_thread(engine, usina_id, usina_nome, modo, meses_selecionados, severidades_ids, progresso, status_var):
    try:
        progresso["value"] = 10
        status_var.set("Carregando severidades...")
        df_sev = carregar_severidades(engine)

        # Resolver tabelas a buscar
        progresso["value"] = 25
        status_var.set("Localizando tabelas de alarmes...")

        if modo == "unico":
            tabelas = tabelas_por_mes_labels(engine, usina_id, [meses_selecionados[0]])
            periodo_label = meses_selecionados[0]
            base_name_pdf = f"relatorio_{_slug(usina_nome)}_{periodo_label}"

        elif modo == "intervalo":
            ym_i, ym_f = meses_selecionados
            tabelas = tabelas_por_intervalo_labels(engine, usina_id, ym_i, ym_f)
            periodo_label = f"{ym_i}_{ym_f}"
            base_name_pdf = f"relatorio_{_slug(usina_nome)}_{ym_i}_{ym_f}"

        else:  # multiplos
            tabelas = tabelas_por_mes_labels(engine, usina_id, meses_selecionados)
            labs_ord = sorted(meses_selecionados)
            periodo_label = labs_ord[0] if len(labs_ord) == 1 else f"{labs_ord[0]}_{labs_ord[-1]}"
            base_name_pdf = f"relatorio_{_slug(usina_nome)}_{periodo_label}"

        if not tabelas:
            status_var.set("Nenhuma tabela de alarmes encontrada para o período/usina.")
            progresso["value"] = 0
            return

        progresso["value"] = 40
        status_var.set("Buscando alarmes...")
        df = buscar_alarmes(engine, usina_id, tabelas, severidades_ids)
        if df.empty:
            status_var.set("Nenhum alarme encontrado no período.")
            progresso["value"] = 0
            return

        progresso["value"] = 55
        status_var.set("Tratando dados...")
        df = parse_datas(df)
        df = calcular_duracao(df)
        df = enriquecer_severidade(df, df_sev)
        df = adicionar_nome_usina(df, usina_id, usina_nome)

        progresso["value"] = 70
        status_var.set("Calculando métricas e gráficos...")

        resumo = resumo_basico(df)
        serie_dia = serie_por_dia(df)
        dist_sev = distribuicao_por_severidade(df)
        top_eq = top_equipamentos(df)
        top_to = top_tele_objetos(df)
        dist_hora = distribuicao_horaria(df)

        imgs = [
            grafico_tempo_por_dia(serie_dia, "Tempo ativo por dia (h)"),
            grafico_severidade(dist_sev, "Duração por severidade (h)"),
            grafico_top_series(top_eq, "equipment_id", "Equipamento", "Top equipamentos por duração (h)"),
            grafico_top_series(top_to, "tele_object_id", "Tele objeto", "Top tele objetos por duração (h)"),
            grafico_distribuicao_horaria(dist_hora, "Distribuição por hora (h)")
        ]

        progresso["value"] = 85
        status_var.set("Gerando PDF...")
        cabecalho = {
            "usina": usina_nome,
            "subtitulo": f"Filtros: severidades={'todas' if not severidades_ids else ','.join(map(str, severidades_ids))}",
            "periodo": periodo_label,
        }
        caminho_pdf = f"outputs/{base_name_pdf}.pdf"
        salvar_pdf_relatorio(caminho_pdf, cabecalho, [i for i in imgs if i], resumo, dist_sev)

        progresso["value"] = 95
        status_var.set("Exportando CSV/XLSX...")
        base_name_plan = base_name_pdf.replace("relatorio_", "dados_")
        salvars = salvar_xlsx_csv(base_name_plan, df, None)

        progresso["value"] = 100
        status_var.set(f"Concluído! PDF: {caminho_pdf} | XLSX: {salvars['xlsx']}")
    except Exception as e:
        status_var.set(f"Erro: {e}")

def _slug(s: str) -> str:
    s = s.lower().strip()
    repl = {
        "ã": "a","õ": "o","â": "a","ê": "e","ô": "o","á": "a","é": "e","í": "i","ó": "o","ú": "u",
        "ç": "c","à": "a","ü": "u"
    }
    for k,v in repl.items():
        s = s.replace(k, v)
    s = "".join(ch if ch.isalnum() else "_" for ch in s)
    while "__" in s:
        s = s.replace("__","_")
    return s.strip("_")