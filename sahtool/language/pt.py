"""Textos en Português. Para agregar un idioma: copiar este archivo, traducir los valores
y sumarlo a LANGS en sahtool/i18n.py."""
NAME = 'Português'

STR = {'nav_title': 'Pastas e arquivos',
 'btn_leer': 'Ler',
 'box_files': 'Arquivos',
 'box_dirs': 'Pastas',
 'box_total': 'Total',
 'box_extr': 'Extraídos',
 'btn_unpack': 'Desempacotar',
 'btn_add': 'Adicionar',
 'btn_replace': 'Substituir',
 'btn_pack': 'Empacotar',
 'btn_compact': 'Compactar',
 'btn_restore': 'Restaurar',
 'btn_extract_sel': 'Extrair Arquivo(s)/Pasta(s)',
 'btn_delete': 'Excluir Arquivo(s)/Pasta(s)',
 'tg_nav': 'Árvore de pastas',
 'tg_view': 'Visualizador',
 'lang_lbl': 'Idioma:',
 'search': 'Buscar:',
 'legend': ' Adicionar / Substituir --> vai ao final do .saf e o .sah aponta para ele (sem limite)\n'
           ' Excluir --> sai do índice; os dados ficam no .saf até usar Compactar\n'
           ' Antes da primeira mudança é salvo data.sah.bak --> Restaurar volta tudo ao original',
 'col_file': 'Arquivo',
 'viewer_hint': 'Selecione uma imagem (.dds .tga .bmp .png .jpg) ou um texto da lista',
 'ign_alpha': 'Ignorar transparência (alfa)',
 'loading': 'Carregando...',
 'cant_show': 'Não é possível mostrar:\n',
 'status_init': "Clique em 'Ler' para abrir um data.sah.",
 'progress': '%.1f%%  -  %d/%d arquivos  -  %s',
 'link_title': 'Link',
 'link_fail': 'Não foi possível abrir o navegador.',
 'loaded': 'Lido: %s   (%s no .saf)',
 'matches': '%d resultados de %d',
 'showing_all': 'Mostrando os %d registros',
 'patched': ' - MODIFICADO (há .bak)',
 'need_sah': "Primeiro clique em 'Ler' e escolha um data.sah.",
 'pick_sah': 'Escolher data.sah',
 'ft_all': 'Todos',
 'unpack_dir': 'Pasta onde desempacotar',
 'unpack_done': 'Desempacotamento concluído !!!\n\n',
 'sel_item': 'Selecione um arquivo ou uma pasta da lista.',
 'extract_dir': 'Pasta onde extrair: %s',
 'n_items': '%d itens',
 'extract_done': 'Extração concluída !!!\n\n',
 'pack_dir': "Pasta a empacotar (a pasta 'data')",
 'save_sah': 'Salvar .sah como (o .saf é criado ao lado)',
 'rep_sel': 'Selecione um arquivo da lista.',
 'rep_one': 'Selecione um único arquivo para substituir.',
 'rep_isdir': 'Isso é uma pasta, escolha um arquivo.',
 'rep_pick': 'Arquivo que substituirá: %s',
 'rep_confirm': 'Substituir dentro de %s:\n'
                '\n'
                '  %s\n'
                '\n'
                'por:\n'
                '\n'
                '  %s\n'
                '\n'
                'O arquivo novo é adicionado ao final do .saf (na primeira vez é salvo data.sah.bak para '
                'poder Restaurar).\n'
                '\n'
                'Continuar?',
 'rep_status': 'Substituído: %s',
 'add_need_dir': 'Selecione na lista a pasta de destino (ou um arquivo dessa pasta) e clique em Adicionar '
                 'novamente.',
 'add_ask': 'Destino dentro do .sah:\n'
            '  %s\n'
            '\n'
            'Sim = escolher arquivos\n'
            'Não = escolher uma pasta\n'
            'Cancelar = sair',
 'add_files': 'Arquivos a adicionar em %s',
 'add_folder': 'Pasta a adicionar em %s',
 'add_conflict': 'Já existem %d arquivo(s) com o mesmo nome:\n'
                 '\n'
                 '%s\n'
                 '\n'
                 'Sim = substituí-los\n'
                 'Não = omiti-los (não adicionar esses)\n'
                 'Cancelar = cancelar tudo',
 'add_none': 'Não há arquivos para adicionar.',
 'del_sel': 'Selecione os arquivos ou pastas a excluir.',
 'del_root': 'Não é possível excluir a pasta raiz.',
 'del_confirm': 'Você vai EXCLUIR do índice (.sah):\n'
                '\n'
                '%s\n'
                '\n'
                '(%d arquivo(s) e %d pasta(s) no total, incluindo o conteúdo das pastas).\n'
                '\n'
                'Os dados ficam no .saf até Compactar; com Restaurar eles voltam.\n'
                '\n'
                'Continuar?',
 'cmp_save': 'Salvar o .sah compactado como (deve ser outro arquivo)',
 'cmp_same': 'Escolha outro nome ou pasta: não é possível compactar sobre o mesmo arquivo.',
 'rst_confirm': 'Voltar %s e seu .saf ao estado original (antes da primeira mudança)?\n'
                '\n'
                'TODAS as mudanças feitas desde então serão perdidas.',
 'e_notsah': "Não é um .sah do Shaiya (falta a assinatura 'SAH'; pode estar criptografado).",
 'e_trunc': 'O .sah está truncado ou corrompido.',
 'e_nosaf': 'Não foi encontrado o .saf junto a %s',
 'e_range': 'Entrada fora do .saf (o .saf não corresponde ou está cortado): %s',
 'e_filetrunc': 'O .saf terminou antes do esperado ao ler %s',
 'e_nofolder': 'A pasta não existe: %s',
 'e_nobak': 'Não há cópia de segurança (data.sah.bak) de uma mudança anterior.',
 'c_warn_hdr': 'Aviso: o cabeçalho diz %d arquivos e o índice tem %d.',
 'c_outside': 'Aviso: %d arquivos apontam para fora do .saf (este .saf não corresponde a este .sah ou está '
              'incompleto).',
 'be_unpacked': 'Desempacotados %d arquivos em %s',
 'be_extracted': 'Extraídos %d arquivos em %s',
 'be_skipped': 'Omitidos (fora do .saf): %d',
 'be_backup': 'Cópia de segurança: %s',
 'be_modified': 'Adicionados: %d arquivos novos, substituídos: %d, excluídos: %d arquivos.',
 'be_created': 'Criado %s + .saf: %d arquivos, %d pastas, %s',
 'be_compacted': 'Compactado em %s + .saf: %s (antes %s).\nPara usá-lo, renomeie para data.sah / data.saf.',
 'be_restored': 'Restaurado ao original: %s',
 'be_crc': "Campo 'extra' = CRC32 em %d de %d arquivos de amostra.",
 'c_files_n': 'arquivos',
 'c_list_sum': '\n%d arquivos, %d pastas, %s',
 'c_menu_title': '=== SAH Tool - Shaiya ===',
 'c_m1': '1) Listar o conteúdo de um .sah',
 'c_m2': '2) Desempacotar .sah/.saf para uma pasta',
 'c_m3': '3) Empacotar uma pasta em um .sah/.saf',
 'c_m4': '4) Compactar (regravar sem sobras)',
 'c_m5': '5) Restaurar ao original',
 'c_m6': '6) Idioma / Language / Idioma',
 'c_m0': '0) Sair',
 'c_opt': 'Opção: ',
 'c_sah_path': 'Caminho do .sah: ',
 'c_outdir': 'Pasta de saída: ',
 'c_srcdir': 'Pasta de origem: ',
 'c_sah_new': 'Novo .sah (ex. novo\\data.sah): ',
 'c_overwrite': 'Já existe, sobrescrever? (s/n): ',
 'c_sure': 'Certeza? (s/n): ',
 'c_lang_ask': 'Idioma (es/pt/en): ',
 'c_notfound': 'Não encontrado no .sah: %s',
 'btn_mkpatch': 'Criar patch',
 'btn_applypatch': 'Aplicar patch',
 'dlg_title': 'Criar patch para o updater',
 'dlg_server': 'Pasta do servidor web (onde ficam UpdateVersion.ini e patch\\):',
 'dlg_number': 'Número do patch:',
 'dlg_name': 'Será criado:  %s',
 'dlg_sources': 'Conteúdo do patch (podem ser combinados):',
 'dlg_src_changes': 'Mudanças feitas no data.sah aberto desde o .bak: %d arquivo(s)',
 'dlg_src_nochanges': 'Mudanças feitas no data.sah aberto (não há .bak: ainda não foi modificado)',
 'dlg_src_data': 'Pasta com arquivos para data\\ (mesma estrutura: item\\, world\\, ...):',
 'dlg_src_loose': 'Arquivos soltos para a pasta do cliente (game.exe, .dll, ...):',
 'dlg_ini': 'Atualizar UpdateVersion.ini (PatchFileVersion = número do patch)',
 'dlg_create': 'Criar',
 'dlg_cancel': 'Cancelar',
 'dlg_need_server': 'Escolha a pasta do servidor web.',
 'dlg_need_src': 'Escolha pelo menos um conteúdo: as mudanças, uma pasta para data\\ ou arquivos soltos.',
 'dlg_exists': 'Já existe %s.\n\nSobrescrever?',
 'dlg_hint': 'O patch é um .zip (deflate) com update.sah + update.saf, os arquivos soltos e delete.lst (o '
             'que se apaga).\n'
             'O updater o baixa se CurrentVersion do cliente (Version.ini) for menor que PatchFileVersion.',
 'ap_pick': 'Escolher o patch (.patch) a aplicar',
 'ap_confirm': 'Aplicar %s sobre %s?\n'
               '\n'
               'Faz o mesmo que o updater: mescla update.sah/.saf em data.sah/.saf (fica .bak para '
               'Restaurar), copia os arquivos soltos para a pasta do cliente e grava CurrentVersion em '
               'Version.ini.',
 'ft_patch': 'Patches do Shaiya',
 'p_empty': 'O patch ficaria vazio.',
 'p_created': 'Patch criado: %s\n  %d arquivo(s) em update.sah/.saf, %d arquivo(s) solto(s), %s',
 'p_deleted_warn': 'Aviso: %d arquivo(s) excluídos do índice NÃO vão no patch (o updater só '
                   'adiciona/substitui):\n'
                   '  %s',
 'p_ini': '%s: PatchFileVersion=%d',
 'p_ini_client': '%s: CurrentVersion=%d',
 'p_applied': 'Patch %s aplicado (%d arquivo(s) solto(s) copiados para o cliente).',
 'c_m7': '7) Criar patch (psNNNN.patch)',
 'c_m8': '8) Aplicar patch a um cliente',
 'c_server': 'Pasta do servidor web: ',
 'c_num': 'Número do patch [%d]: ',
 'c_datadir': 'Pasta para data\\ (Enter = nenhuma): ',
 'c_changes': 'data.sah com mudanças (Enter = nenhum): ',
 'c_loose': 'Pasta de arquivos soltos (Enter = nenhuma): ',
 'c_patchfile': 'Arquivo .patch: ',
 'upd_title': 'Shaiya Updater',
 'upd_checking': 'Procurando atualizações em %s ...',
 'upd_conn_fail': 'Não foi possível conectar ao servidor de patches:\n%s\n\n%s',
 'upd_versions': 'Versão instalada: %d   -   versão do servidor: %d',
 'upd_downloading': 'Baixando %s  (%d de %d)  %s / %s  ·  %s/s  ·  faltam %s',
 'upd_applying': 'Aplicando %s  (%d de %d)',
 'upd_uptodate': 'O jogo está atualizado (versão %d).',
 'upd_done': 'Atualizado para a versão %d.',
 'upd_play': 'Jogar',
 'upd_exit': 'Sair',
 'upd_retry': 'Tentar de novo',
 'upd_err': 'Erro ao atualizar:\n%s',
 'upd_nogame': 'Não foi encontrado %s na pasta do jogo.',
 'upd_nodata': 'Não foi encontrado %s. Coloque o updater na pasta do cliente (junto ao data.sah).',
 'upd_badini': 'O servidor respondeu, mas UpdateVersion.ini não tem PatchFileVersion.',
 'upd_cfg_hint': 'Verifique Url= em %s',
 'upd_launching': 'Abrindo %s ...',
 'upd_uac_cancel': 'O Windows não deu permissão de administrador (o aviso do UAC foi cancelado).',
 'upd_launch_fail': 'O Windows não conseguiu abrir %s (código %d: %s). Detalhes em updater.log',
 'upd_news': 'Notícias',
 'upd_bar_file': 'Arquivo',
 'upd_bar_total': 'Total',
 'ap_backup_ask': 'Salvar uma cópia dos arquivos que este patch vai substituir?\n'
                  '\n'
                  'Eles serão salvos em:\n'
                  '%s\n'
                  '\n'
                  'Com essa pasta depois você pode criar um patch que reverta a mudança (Criar patch > Da '
                  'cópia de segurança): devolve os arquivos originais e apaga os que o patch adicionou.',
 'p_backup_done': 'Cópia de segurança: %d arquivo(s) que serão substituídos, em %s',
 'p_backup_new': 'Nota: %d arquivo(s) do patch são novos. Os do data.sah ficam no delete.lst da cópia: o '
                 'patch de reversão os apaga. Soltos novos (game.exe, dll...) não podem ser apagados por um '
                 'patch:\n'
                 '  %s',
 'bk_readme': 'Cópia de segurança feita antes de aplicar %s sobre %s.\n'
              'Para reverter: SAH Tool > Criar patch > Da cópia de segurança > escolher esta pasta.\n'
              'data\\ = arquivos do data.sah    sueltos\\ = arquivos da pasta do cliente    delete.lst = '
              'novos a apagar',
 'bk_replaced': 'Substituídos (estão nesta cópia, %d):',
 'bk_new': 'Novos (não existiam; os do data.sah estão em delete.lst e o patch de reversão os apaga, %d):',
 'dlg_from_backup': 'Da cópia de segurança (reverter)...',
 'dlg_backup_pick': 'Pasta da cópia de segurança (backup_parches\\psNNNN)',
 'dlg_backup_bad': 'Essa pasta não tem data\\ nem sueltos\\ (não é uma cópia de segurança de um patch).',
 'c_backup': 'Salvar cópia do que será substituído? (s/n): ',
 'fmt_ok': 'Formato do .sah: padrão (correto).',
 'fmt_root': "Formato: a pasta raiz se chama '%s' (deveria não ter nome). shStudio, SAH-Editor e os "
             'conversores de SData não encontram os arquivos.',
 'fmt_version': "Formato: %d arquivo(s) têm o campo 'versão' diferente de 0 (o original usa 0).",
 'fmt_fixed': 'Reparado: %s ficou no formato padrão (o .saf não foi alterado).',
 'fmt_ask': 'Este data.sah não está no formato padrão:\n'
            '\n'
            '%s\n'
            '\n'
            'Repará-lo agora? Só o .sah é regravado (alguns MB); o .saf não é alterado e uma cópia fica em '
            'data.sah.fmtbak.',
 'btn_fixformat': 'Reparar formato',
 'p_zipping': 'Comprimindo %s',
 'upd_compacting': 'Compactando data.saf (libera %s)...',
 'upd_compacting_p': 'Compactando data.saf (libera %s)...  %d%%',
 'upd_freed': 'Foram liberados %s.',
 'cmp_nothing': 'Não é preciso compactar (sobram %s).',
 'cmp_nospace': 'Não foi compactado: são necessários %s livres no disco e há %s.',
 'cmp_label': 'Compactando %s',
 'be_compacted_inplace': 'Compactado no lugar: foram liberados %s (data.saf agora tem %s). Restaurar não '
                         'está mais disponível (data.sah.bak foi apagado).',
 'cmp_where': 'Compactar no mesmo lugar?\n'
              '\n'
              'Sim = regrava data.sah/data.saf aqui mesmo (sobram %s). É preciso espaço livre para um .saf '
              'novo e depois não dá mais para Restaurar.\n'
              'Não = salvar a versão compactada em outro arquivo.',
 'pl_title': 'Reprodutor',
 'pl_volume': 'Volume:',
 'pl_loop': 'Repetir',
 'pl_autoplay': 'Tocar ao escolher',
 'pl_unavailable': 'A reprodução de som está disponível no Windows.',
 'pl_error': 'Não foi possível tocar: %s',
 'btn_sdata': 'Editar SData',
 'sd_title': 'Editor de SData',
 'sd_pick': 'Selecione um arquivo .SData da lista (por exemplo Item\\Item.SData).',
 'sd_encoding': 'Texto:',
 'sd_encrypted': 'criptografado (SEED)',
 'sd_plain': 'sem criptografia',
 'sd_save_sah': 'Salvar no data.sah',
 'sd_save_file': 'Salvar como arquivo...',
 'sd_export_csv': 'Exportar CSV',
 'sd_import_csv': 'Importar CSV',
 'sd_dup': 'Duplicar linha',
 'sd_del': 'Apagar linha(s)',
 'sd_export_plain': 'Exportar descriptografado...',
 'sd_import_plain': 'Substituir por arquivo...',
 'sd_status': '%d de %d linhas visíveis  -  %d alteração(ões) não salva(s)  -  clique duplo numa célula para '
              'editar',
 'sd_fixed_rows': 'Esta tabela tem um número fixo de linhas (não dá para adicionar nem apagar).',
 'sd_del_confirm': 'Apagar %d linha(s)?',
 'sd_csv_out': 'Exportadas %d linhas para:\n%s',
 'sd_csv_in': 'Importado: %d valor(es) alterados. Revise e salve.',
 'sd_csv_cols': 'Faltam colunas no CSV: %s',
 'sd_csv_rows': 'A tabela tem %d linhas fixas e o CSV traz %d.',
 'sd_enc_lose': 'Trocar a codificação relê o arquivo e as alterações não salvas se perdem. Continuar?',
 'sd_close_unsaved': 'Há alterações não salvas. Fechar mesmo assim?',
 'sd_saved_to': 'Salvo em:\n%s',
 'sd_unsupported': 'Ainda não há tabela para %s.\n'
                   'Você pode exportá-lo descriptografado para usar em outra ferramenta e depois colocá-lo '
                   'de volta (é criptografado igual ao original).',
 'sd_enc_state': 'Criptografado: %s   -   tamanho descriptografado: %d bytes',
 'yes': 'sim',
 'no': 'não',
 'sq_title': 'Gerar SQL',
 'sq_rows': 'Linhas:',
 'sq_changed': 'alteradas (%d)',
 'sq_selected': 'selecionadas (%d)',
 'sq_all': 'todas (%d)',
 'sq_mode': 'Modo:',
 'sq_upsert': 'Atualizar ou adicionar (não apaga nada)',
 'sq_replace': 'Substituir a tabela inteira',
 'sq_save': 'Salvar .sql...',
 'sq_copy': 'Copiar',
 'sq_copied': 'Copiado para a área de transferência. Cole no SQL Server Management Studio e execute (F5).',
 'sq_exec': 'Executar no servidor...',
 'sq_trunc': 'visualização cortada; o arquivo e a cópia vão completos',
 'sq_count': '%d linha(s) - %d KB',
 'sq_hint': 'Para PS_GameDefs: Item.SData -> Items, Skill.SData/NpcSkill.SData -> Skills, Cash.SData -> '
            'ProductList. As alterações do cliente e da base têm que coincidir. Reinicie o servidor do jogo '
            'depois de aplicar.',
 'sq_warn_replace': 'CUIDADO: apaga a tabela e recarrega com o SData. Faça uma cópia da base antes (Backup '
                    'no SSMS).',
 'sq_no_pyodbc': 'Para executar direto é preciso o pacote pyodbc (pip install pyodbc; o .exe já traz). '
                 'Enquanto isso: Salvar .sql ou Copiar, e execute no SQL Server Management Studio.',
 'sq_server': 'Servidor (IP\\instância):',
 'sq_user': 'Usuário:',
 'sq_pass': 'Senha:',
 'sq_trusted': 'Autenticação do Windows',
 'sq_exec_hint': 'A senha não é salva. O SQL Server da máquina virtual tem que aceitar conexões TCP (SQL '
                 'Server Configuration Manager > TCP/IP habilitado, porta 1433 aberta no firewall).',
 'sq_exec_confirm': 'Executar o script em %s (base PS_GameDefs)?',
 'sq_exec_ok': 'Pronto: %d lote(s) executados.',
 'sq_exec_err': 'Erro: %s',
 'btn_convert': 'Converter SData',
 'cv_title': 'Converter SData',
 'cv_add_disk': 'Adicionar do disco...',
 'cv_add_sah': 'Adicionar todos os SData do data.sah',
 'cv_clear': 'Limpar',
 'cv_action': 'O que fazer (com os escolhidos na lista, ou com todos se nenhum for escolhido)',
 'cv_decrypt': 'Descriptografar',
 'cv_encrypt': 'Criptografar',
 'cv_to_csv': 'SData → CSV',
 'cv_from_csv': 'CSV → SData',
 'cv_to_sql': 'SData → SQL',
 'cv_out': 'Pasta de saída (e dos CSV):',
 'cv_put_sah': 'Colocar os SData resultantes no data.sah',
 'cv_hint': 'CSV → SData: usa o SData original da lista e procura na pasta de saída o CSV com o mesmo nome '
            'gerado por SData → CSV (Item.csv, Skill.csv...). Dá para editar o CSV no Excel; linhas '
            'adicionadas ou removidas também contam.',
 'cv_run': 'Converter',
 'cv_need': 'Adicione arquivos e escolha a pasta de saída.',
 'cv_no_table': 'este arquivo não tem tabela (use Descriptografar/Criptografar)',
 'cv_put_done': 'Colocando %d arquivo(s) no data.sah...',
 'cv_done': 'Concluído.',
 'cv_plain_note': 'no cliente original este arquivo vai SEM criptografia; use o descriptografado se for '
                  'colocá-lo no data.sah',
 'dlg_src_delete': 'Arquivos a apagar do data.sah (delete.lst, um caminho por linha: Item\\velho.dds):',
 'p_dels': 'delete.lst: o patch apaga %d arquivo(s) do data.sah:\n  %s',
 'bk_deleted': 'o patch apaga',
 'pf_badcomp': '%s usa uma compressão que não pode ser lida (tipo %d). Recompacte o patch como .zip normal '
               '(deflate).',
 'pf_backslash': 'caminhos do zip com barra invertida (\\)',
 'pf_names': 'nomes diferentes: %s %s (o padrão é update.sah / update.saf / delete.lst)',
 'pf_nopair': 'O patch traz um .sah ou .saf sem o seu par: está incompleto.',
 'pf_prefix': 'tudo está dentro da pasta "%s" do zip',
 'pf_root': 'update.sah com a raiz com nome ("%s")',
 'pf_version': 'update.sah com o campo versão diferente de 0 em %d arquivo(s)',
 'pf_datadir': 'update.sah com tudo dentro de uma pasta "data" (é removida)',
 'pf_dupes': 'update.sah com %d pasta(s)/arquivo(s) repetidos (são unidos)',
 'pf_outside': 'Patch danificado: %s (e %d no total) aponta para fora do .saf. Nada foi aplicado.',
 'pf_crc': 'Patch danificado: %s falha na verificação do zip (download incompleto?).',
 'pf_badzip': '%s não é um patch válido (zip): %s',
 'pf_ok': '%s já está no formato padrão.',
 'pf_fixed': 'Patch reparado: %s (o original ficou como .orig)\nCorrigido:\n%s',
 'pf_issues': 'Diferenças com o formato padrão (corrigidas ao aplicar; fixpatch deixa padrão):',
 'pv_info': '%s aberto (somente leitura): %d arquivo(s) solto(s), %d a apagar.',
 'pv_loose': 'Arquivos soltos (copiados para a pasta do cliente):',
 'pv_title': '(patch, somente leitura)',
 'pv_readonly': 'Isto é um patch aberto para visualizar. Para mudá-lo, extraia o que precisar e crie um '
                'patch novo.',
 'pv_fix_ask': '%s não está no formato padrão:\n'
               '%s\n'
               '\n'
               'O SAH Tool e o Shaiya Updater o aplicam igual, mas outros updaters podem falhar. Reparar '
               'agora? (o original fica como .orig)',
 'e_nofile': 'O arquivo não existe: %s',
 'p_upd_notexe': '%s não é um .exe.',
 'p_upd_published': 'Updater novo publicado: %s\n'
                    '%s: UpdaterVersion=%d (os jogadores o baixam ao abrir o updater)',
 'dlg_src_updater': 'ShaiyaUpdater.exe novo (opcional: publicado em updater\\ e os jogadores se atualizam '
                    'sozinhos):',
 'upd_self_dl': 'Baixando o updater novo (versão %d)...',
 'upd_self_restart': 'Updater atualizado: reiniciando...',
 'upd_self_bad': 'O updater novo do servidor não é um .exe válido.',
 'btn_3d': 'Ver 3D',
 'm3d_title': 'Visualizador 3D',
 'm3d_pause': 'Pausa',
 'm3d_play': 'Animar',
 'm3d_spin': 'Girar sozinho',
 'm3d_effects': 'Efeitos',
 'm3d_reset': 'Vista inicial',
 'm3d_png': 'Salvar PNG',
 'm3d_hint': 'Arrastar: girar · Roda: zoom · Duplo clique: vista inicial',
 'm3d_rest': '(pose de repouso)',
 'm3d_none': 'Este arquivo não tem modelos para mostrar.',
 'm3d_norow': 'Esta linha não tem modelo (vazia ou a malha não está no data.sah).',
 'm3d_cant': 'Não foi possível mostrar em 3D.',
 'm3d_pick': 'Escolha um arquivo .MON, .3DC, .3DO, .ITM, .MLT, .SMOD, .VANI, .3DE ou .EFT da lista.',
 'm3d_numpy': 'O visualizador 3D precisa do numpy (pip install numpy). O .exe do build_exe.bat já o traz.',
 'm3d_dbl_hint': 'Modelo 3D\n\nDuplo clique ou "Ver 3D" para vê-lo girando.',
 'sd_tab_all': 'Todos',
 'cp_edit': 'Editar produto...',
 'cp_title': 'Produto',
 'cp_name': 'Nome:',
 'cp_code': 'Código:',
 'cp_desc': 'Descrição:',
 'cp_bag': 'Bolsa:',
 'cp_cost': 'Preço:',
 'cp_icon': 'Ícone:',
 'cp_items': 'Itens do pacote (ItemID · quantidade)',
 'cp_browse': 'Procurar itens...',
 'cp_use': 'Usar na casa',
 'cp_noitems': 'Item\\Item.SData não foi encontrado no data.sah aberto.',
 'sd_3d_nosah': 'Abra o SData a partir do data.sah (duplo clique na lista) para ver os modelos.',
 'sd_3d_none': 'Esta linha não tem modelo 3D (ou a tabela de modelos não está no data.sah).',
 'sd_sel_info': 'Arquivo SData: %s\n\nDuplo clique ou "Editar SData" para abri-lo.',
 'mq_title': 'Mercador',
 'mq_edit': 'Editar mercador...',
 'mq_type': 'Tipo:',
 'mq_sell': 'Vende para:',
 'mq_welcome': 'Mensagem de boas-vindas:',
 'mq_sold': 'Itens que vende:',
 'mq_avail': 'Itens disponíveis (duplo clique ou << para adicionar)',
 'mq_remove': 'Remover',
 'mq_pick': 'Escolha um mercador na aba Merchants.',
 'upd_self_dl_p': 'Baixando o updater novo (versão %d)  %s / %s  ·  %s/s  ·  faltam %s'}
