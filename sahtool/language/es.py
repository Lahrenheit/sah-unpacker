"""Textos en Español. Para agregar un idioma: copiar este archivo, traducir los valores
y sumarlo a LANGS en sahtool/i18n.py."""
NAME = 'Español'

STR = {'nav_title': 'Carpetas y archivos',
 'btn_leer': 'Leer',
 'box_files': 'Archivos',
 'box_dirs': 'Dirs',
 'box_total': 'Total',
 'box_extr': 'Extraidos',
 'btn_unpack': 'Desempaquetar',
 'btn_add': 'Añadir',
 'btn_replace': 'Reemplazar',
 'btn_pack': 'Empaquetar',
 'btn_compact': 'Compactar',
 'btn_restore': 'Restaurar',
 'btn_extract_sel': 'Extraer Archivo(s)/Carpeta(s)',
 'btn_delete': 'Eliminar Archivo(s)/Carpeta(s)',
 'tg_nav': 'Árbol de carpetas',
 'tg_view': 'Visor',
 'lang_lbl': 'Idioma:',
 'search': 'Buscar:',
 'legend': ' Añadir / Reemplazar --> va al final del .saf y el .sah apunta a él (sin límite de tamaño)\n'
           ' Eliminar --> se quita del índice; los datos quedan en el .saf hasta usar Compactar\n'
           ' Antes del primer cambio se guarda data.sah.bak --> Restaurar vuelve todo al original',
 'col_file': 'Archivo',
 'viewer_hint': 'Selecciona una imagen (.dds .tga .bmp .png .jpg) o un texto de la lista',
 'ign_alpha': 'Ignorar transparencia (alfa)',
 'loading': 'Cargando...',
 'cant_show': 'No se puede mostrar:\n',
 'status_init': "Pulsa 'Leer' para abrir un data.sah.",
 'progress': '%.1f%%  -  %d/%d archivos  -  %s',
 'link_title': 'Enlace',
 'link_fail': 'No se pudo abrir el navegador.',
 'loaded': 'Leido: %s   (%s en el .saf)',
 'matches': '%d coincidencias de %d',
 'showing_all': 'Mostrando los %d registros',
 'patched': ' - PARCHEADO (hay .bak)',
 'need_sah': "Primero pulsa 'Leer' y elige un data.sah.",
 'pick_sah': 'Elegir data.sah',
 'ft_all': 'Todos',
 'unpack_dir': 'Carpeta donde desempaquetar',
 'unpack_done': 'Desempaquetado Finalizado !!!\n\n',
 'sel_item': 'Selecciona un archivo o una carpeta de la lista.',
 'extract_dir': 'Carpeta donde extraer: %s',
 'n_items': '%d elementos',
 'extract_done': 'Extraccion Finalizada !!!\n\n',
 'pack_dir': "Carpeta a empaquetar (la carpeta 'data')",
 'save_sah': 'Guardar .sah como (el .saf se crea al lado)',
 'rep_sel': 'Selecciona un archivo de la lista.',
 'rep_one': 'Selecciona un solo archivo para reemplazar.',
 'rep_isdir': 'Eso es una carpeta, elige un archivo.',
 'rep_pick': 'Archivo que reemplazara a: %s',
 'rep_confirm': 'Reemplazar dentro de %s:\n'
                '\n'
                '  %s\n'
                '\n'
                'por:\n'
                '\n'
                '  %s\n'
                '\n'
                'El archivo nuevo se agrega al final del .saf (la primera vez se guarda data.sah.bak para '
                'poder Restaurar).\n'
                '\n'
                'Continuar?',
 'rep_status': 'Reemplazado: %s',
 'add_need_dir': 'Selecciona en la lista la carpeta de destino (o un archivo de esa carpeta) y vuelve a '
                 'pulsar Añadir.',
 'add_ask': 'Destino dentro del .sah:\n'
            '  %s\n'
            '\n'
            'Si = elegir archivos\n'
            'No = elegir una carpeta\n'
            'Cancelar = salir',
 'add_files': 'Archivos a añadir en %s',
 'add_folder': 'Carpeta a añadir en %s',
 'add_conflict': 'Ya existen %d archivo(s) con el mismo nombre:\n'
                 '\n'
                 '%s\n'
                 '\n'
                 'Si = reemplazarlos\n'
                 'No = omitirlos (no añadir esos)\n'
                 'Cancelar = cancelar todo',
 'add_none': 'No hay archivos para añadir.',
 'del_sel': 'Selecciona los archivos o carpetas a eliminar.',
 'del_root': 'No se puede eliminar la carpeta raiz.',
 'del_confirm': 'Vas a ELIMINAR del indice (.sah):\n'
                '\n'
                '%s\n'
                '\n'
                '(%d archivo(s) y %d carpeta(s) en total, incluido el contenido de las carpetas).\n'
                '\n'
                'Los datos quedan en el .saf hasta Compactar; con Restaurar se recuperan.\n'
                '\n'
                'Continuar?',
 'cmp_save': 'Guardar el .sah compactado como (debe ser otro archivo)',
 'cmp_same': 'Elige otro nombre o carpeta: no se puede compactar sobre el mismo archivo.',
 'rst_confirm': 'Volver %s y su .saf al estado original (antes del primer cambio)?\n'
                '\n'
                'Se pierden TODOS los cambios hechos desde entonces.',
 'e_notsah': "No es un .sah de Shaiya (falta la firma 'SAH'; puede estar cifrado).",
 'e_trunc': 'El .sah esta truncado o corrupto.',
 'e_nosaf': 'No se encuentra el .saf junto a %s',
 'e_range': 'Entrada fuera del .saf (el .saf no corresponde o esta recortado): %s',
 'e_filetrunc': 'El .saf termino antes de lo esperado leyendo %s',
 'e_nofolder': 'No existe la carpeta: %s',
 'e_nobak': 'No hay copia de seguridad (data.sah.bak) de un cambio anterior.',
 'c_warn_hdr': 'Aviso: la cabecera dice %d archivos y el indice tiene %d.',
 'c_outside': 'Aviso: %d archivos apuntan fuera del .saf (este .saf no corresponde a este .sah o esta '
              'incompleto).',
 'be_unpacked': 'Desempaquetados %d archivos en %s',
 'be_extracted': 'Extraidos %d archivos en %s',
 'be_skipped': 'Omitidos (fuera del .saf): %d',
 'be_backup': 'Copia de seguridad: %s',
 'be_modified': 'Anadidos: %d archivos nuevos, reemplazados: %d, eliminados: %d archivos.',
 'be_created': 'Creado %s + .saf: %d archivos, %d carpetas, %s',
 'be_compacted': 'Compactado en %s + .saf: %s (antes %s).\nPara usarlo, renombralo a data.sah / data.saf.',
 'be_restored': 'Restaurado al original: %s',
 'be_crc': "Campo 'extra' = CRC32 en %d de %d archivos de muestra.",
 'c_files_n': 'archivos',
 'c_list_sum': '\n%d archivos, %d carpetas, %s',
 'c_menu_title': '=== SAH Tool - Shaiya ===',
 'c_m1': '1) Listar contenido de un .sah',
 'c_m2': '2) Desempaquetar .sah/.saf a una carpeta',
 'c_m3': '3) Empaquetar una carpeta en un .sah/.saf',
 'c_m4': '4) Compactar (reescribir sin restos)',
 'c_m5': '5) Restaurar al original',
 'c_m6': '6) Idioma / Language / Idioma',
 'c_m0': '0) Salir',
 'c_opt': 'Opcion: ',
 'c_sah_path': 'Ruta del .sah: ',
 'c_outdir': 'Carpeta de salida: ',
 'c_srcdir': 'Carpeta origen: ',
 'c_sah_new': 'Nuevo .sah (ej. nuevo\\data.sah): ',
 'c_overwrite': 'Ya existe, sobrescribir? (s/n): ',
 'c_sure': 'Seguro? (s/n): ',
 'c_lang_ask': 'Idioma (es/pt/en): ',
 'c_notfound': 'No se encontro en el .sah: %s'}
