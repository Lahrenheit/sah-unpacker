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
 'c_notfound': 'Não encontrado no .sah: %s'}
