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
 'dlg_hint': 'O patch é um .zip (deflate) com update.sah + update.saf e os arquivos soltos.\nO updater o baixa se CurrentVersion do cliente (Version.ini) for menor que PatchFileVersion.',
 'ap_pick': 'Escolher o patch (.patch) a aplicar',
 'ap_confirm': 'Aplicar %s sobre %s?\n\nFaz o mesmo que o updater: mescla update.sah/.saf em data.sah/.saf (fica .bak para Restaurar), copia os arquivos soltos para a pasta do cliente e grava CurrentVersion em Version.ini.',
 'ft_patch': 'Patches do Shaiya',
 'p_empty': 'O patch ficaria vazio.',
 'p_created': 'Patch criado: %s\n  %d arquivo(s) em update.sah/.saf, %d arquivo(s) solto(s), %s',
 'p_deleted_warn': 'Aviso: %d arquivo(s) excluídos do índice NÃO vão no patch (o updater só adiciona/substitui):\n  %s',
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
 'upd_downloading': 'Baixando %s  (%d de %d)  %s / %s',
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
 'ap_backup_ask': 'Salvar uma cópia dos arquivos que este patch vai substituir?\n\nEles serão salvos em:\n%s\n\nCom essa pasta depois você pode criar um patch que reverta a mudança (Criar patch > Da cópia de segurança).',
 'p_backup_done': 'Cópia de segurança: %d arquivo(s) que serão substituídos, em %s',
 'p_backup_new': 'Aviso: %d arquivo(s) do patch são NOVOS (não existiam): um patch de reversão não consegue apagá-los (o updater só adiciona/substitui):\n  %s',
 'bk_readme': 'Cópia de segurança feita antes de aplicar %s sobre %s.\nPara reverter: SAH Tool > Criar patch > Da cópia de segurança > escolher esta pasta.\ndata\\ = arquivos do data.sah    sueltos\\ = arquivos da pasta do cliente',
 'bk_replaced': 'Substituídos (estão nesta cópia, %d):',
 'bk_new': 'Novos (não existiam antes; um patch não consegue apagá-los, %d):',
 'dlg_from_backup': 'Da cópia de segurança (reverter)...',
 'dlg_backup_pick': 'Pasta da cópia de segurança (backup_parches\\psNNNN)',
 'dlg_backup_bad': 'Essa pasta não tem data\\ nem sueltos\\ (não é uma cópia de segurança de um patch).',
 'c_backup': 'Salvar cópia do que será substituído? (s/n): ',
}
