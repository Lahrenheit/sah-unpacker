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
 'c_notfound': 'No se encontro en el .sah: %s',
 'btn_mkpatch': 'Crear parche',
 'btn_applypatch': 'Aplicar parche',
 'dlg_title': 'Crear parche para el updater',
 'dlg_server': 'Carpeta del servidor web (donde van UpdateVersion.ini y patch\\):',
 'dlg_number': 'Número de parche:',
 'dlg_name': 'Se creará:  %s',
 'dlg_sources': 'Contenido del parche (se pueden combinar):',
 'dlg_src_changes': 'Cambios hechos en el data.sah abierto desde el .bak: %d archivo(s)',
 'dlg_src_nochanges': 'Cambios hechos en el data.sah abierto (no hay .bak: todavía no se modificó)',
 'dlg_src_data': 'Carpeta con archivos para data\\ (misma estructura: item\\, world\\, ...):',
 'dlg_src_loose': 'Archivos sueltos para la carpeta del cliente (game.exe, .dll, ...):',
 'dlg_ini': 'Actualizar UpdateVersion.ini (PatchFileVersion = número del parche)',
 'dlg_create': 'Crear',
 'dlg_cancel': 'Cancelar',
 'dlg_need_server': 'Elegí la carpeta del servidor web.',
 'dlg_need_src': 'Elegí al menos un contenido: los cambios, una carpeta para data\\ o archivos sueltos.',
 'dlg_exists': 'Ya existe %s.\n\n¿Sobrescribirlo?',
 'dlg_hint': 'El parche es un .zip (deflate) con update.sah + update.saf y los archivos sueltos.\nEl updater lo baja si CurrentVersion del cliente (Version.ini) es menor que PatchFileVersion.',
 'ap_pick': 'Elegir el parche (.patch) a aplicar',
 'ap_confirm': '¿Aplicar %s sobre %s?\n\nHace lo mismo que el updater: mezcla update.sah/.saf en data.sah/.saf (queda .bak para Restaurar), copia los archivos sueltos a la carpeta del cliente y pone CurrentVersion en Version.ini.',
 'ft_patch': 'Parches de Shaiya',
 'p_empty': 'El parche quedaría vacío.',
 'p_created': 'Parche creado: %s\n  %d archivo(s) en update.sah/.saf, %d archivo(s) suelto(s), %s',
 'p_deleted_warn': 'Aviso: %d archivo(s) eliminados del índice NO van en el parche (el updater solo agrega/reemplaza):\n  %s',
 'p_ini': '%s: PatchFileVersion=%d',
 'p_ini_client': '%s: CurrentVersion=%d',
 'p_applied': 'Parche %s aplicado (%d archivo(s) suelto(s) copiados al cliente).',
 'c_m7': '7) Crear parche (psNNNN.patch)',
 'c_m8': '8) Aplicar parche a un cliente',
 'c_server': 'Carpeta del servidor web: ',
 'c_num': 'Número de parche [%d]: ',
 'c_datadir': 'Carpeta para data\\ (Enter = ninguna): ',
 'c_changes': 'data.sah con cambios (Enter = ninguno): ',
 'c_loose': 'Carpeta de archivos sueltos (Enter = ninguna): ',
 'c_patchfile': 'Archivo .patch: ',
 'upd_title': 'Shaiya Updater',
 'upd_checking': 'Buscando actualizaciones en %s ...',
 'upd_conn_fail': 'No se pudo conectar con el servidor de parches:\n%s\n\n%s',
 'upd_versions': 'Versión instalada: %d   -   versión del servidor: %d',
 'upd_downloading': 'Descargando %s  (%d de %d)  %s / %s',
 'upd_applying': 'Aplicando %s  (%d de %d)',
 'upd_uptodate': 'El juego está actualizado (versión %d).',
 'upd_done': 'Actualizado a la versión %d.',
 'upd_play': 'Jugar',
 'upd_exit': 'Salir',
 'upd_retry': 'Reintentar',
 'upd_err': 'Error al actualizar:\n%s',
 'upd_nogame': 'No se encontró %s en la carpeta del juego.',
 'upd_nodata': 'No se encontró %s. Poné el updater en la carpeta del cliente (junto a data.sah).',
 'upd_badini': 'El servidor respondió, pero UpdateVersion.ini no tiene PatchFileVersion.',
 'upd_cfg_hint': 'Revisá Url= en %s',
 'upd_launching': 'Abriendo %s ...',
 'upd_uac_cancel': 'Windows no dio permiso de administrador (se canceló el aviso de UAC).',
 'upd_launch_fail': 'Windows no pudo abrir %s (código %d: %s). Detalle en updater.log',
 'upd_news': 'Noticias',
 'upd_bar_file': 'Archivo',
 'upd_bar_total': 'Total',
 'ap_backup_ask': '¿Guardar una copia de los archivos que este parche va a reemplazar?\n\nSe guardan en:\n%s\n\nCon esa carpeta después podés crear un parche que revierta el cambio (Crear parche > Desde copia de seguridad).',
 'p_backup_done': 'Copia de seguridad: %d archivo(s) que se reemplazan, en %s',
 'p_backup_new': 'Aviso: %d archivo(s) del parche son NUEVOS (no existían): un parche de reversión no los puede borrar (el updater solo agrega/reemplaza):\n  %s',
 'bk_readme': 'Copia de seguridad tomada antes de aplicar %s sobre %s.\nPara revertir: SAH Tool > Crear parche > Desde copia de seguridad > elegir esta carpeta.\ndata\\ = archivos de data.sah    sueltos\\ = archivos de la carpeta del cliente',
 'bk_replaced': 'Reemplazados (están en esta copia, %d):',
 'bk_new': 'Nuevos (no existían antes; un parche no los puede borrar, %d):',
 'dlg_from_backup': 'Desde copia de seguridad (revertir)...',
 'dlg_backup_pick': 'Carpeta de copia de seguridad (backup_parches\\psNNNN)',
 'dlg_backup_bad': 'Esa carpeta no tiene data\\ ni sueltos\\ (no es una copia de seguridad de un parche).',
 'c_backup': 'Guardar copia de lo que se reemplaza? (s/n): ',
}
