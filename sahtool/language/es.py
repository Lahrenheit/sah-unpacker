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
 'dlg_hint': 'El parche es un .zip (deflate) con update.sah + update.saf, los archivos sueltos y delete.lst '
             '(lo que se borra).\n'
             'El updater lo baja si CurrentVersion del cliente (Version.ini) es menor que PatchFileVersion.',
 'ap_pick': 'Elegir el parche (.patch) a aplicar',
 'ap_confirm': '¿Aplicar %s sobre %s?\n'
               '\n'
               'Hace lo mismo que el updater: mezcla update.sah/.saf en data.sah/.saf (queda .bak para '
               'Restaurar), copia los archivos sueltos a la carpeta del cliente y pone CurrentVersion en '
               'Version.ini.',
 'ft_patch': 'Parches de Shaiya',
 'p_empty': 'El parche quedaría vacío.',
 'p_created': 'Parche creado: %s\n  %d archivo(s) en update.sah/.saf, %d archivo(s) suelto(s), %s',
 'p_deleted_warn': 'Aviso: %d archivo(s) eliminados del índice NO van en el parche (el updater solo '
                   'agrega/reemplaza):\n'
                   '  %s',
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
 'upd_downloading': 'Descargando %s  (%d de %d)  %s / %s  ·  %s/s  ·  faltan %s',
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
 'ap_backup_ask': '¿Guardar una copia de los archivos que este parche va a reemplazar?\n'
                  '\n'
                  'Se guardan en:\n'
                  '%s\n'
                  '\n'
                  'Con esa carpeta después podés crear un parche que revierta el cambio (Crear parche > '
                  'Desde copia de seguridad): devuelve los archivos originales y borra los que el parche '
                  'agregó.',
 'p_backup_done': 'Copia de seguridad: %d archivo(s) que se reemplazan, en %s',
 'p_backup_new': 'Nota: %d archivo(s) del parche son nuevos. Los de data.sah quedan en delete.lst de la '
                 'copia: el parche de reversión los borra. Los sueltos nuevos (game.exe, dll...) no se '
                 'pueden borrar con un parche:\n'
                 '  %s',
 'bk_readme': 'Copia de seguridad tomada antes de aplicar %s sobre %s.\n'
              'Para revertir: SAH Tool > Crear parche > Desde copia de seguridad > elegir esta carpeta.\n'
              'data\\ = archivos de data.sah    sueltos\\ = archivos de la carpeta del cliente    delete.lst '
              '= nuevos a borrar',
 'bk_replaced': 'Reemplazados (están en esta copia, %d):',
 'bk_new': 'Nuevos (no existían; los de data.sah están en delete.lst y el parche de reversión los borra, '
           '%d):',
 'dlg_from_backup': 'Desde copia de seguridad (revertir)...',
 'dlg_backup_pick': 'Carpeta de copia de seguridad (backup_parches\\psNNNN)',
 'dlg_backup_bad': 'Esa carpeta no tiene data\\ ni sueltos\\ (no es una copia de seguridad de un parche).',
 'c_backup': 'Guardar copia de lo que se reemplaza? (s/n): ',
 'fmt_ok': 'Formato del .sah: estándar (correcto).',
 'fmt_root': "Formato: la carpeta raíz se llama '%s' (debería no tener nombre). shStudio, SAH-Editor y los "
             'conversores de SData no encuentran los archivos.',
 'fmt_version': "Formato: %d archivo(s) tienen el campo 'versión' distinto de 0 (el original usa 0).",
 'fmt_fixed': 'Reparado: %s quedó en formato estándar (el .saf no se tocó).',
 'fmt_ask': 'Este data.sah no está en el formato estándar:\n'
            '\n'
            '%s\n'
            '\n'
            '¿Repararlo ahora? Solo se reescribe el .sah (unos MB); el .saf no se toca y se guarda una copia '
            'en data.sah.fmtbak.',
 'btn_fixformat': 'Reparar formato',
 'p_zipping': 'Comprimiendo %s',
 'upd_compacting': 'Compactando data.saf (libera %s)...',
 'upd_compacting_p': 'Compactando data.saf (libera %s)...  %d%%',
 'upd_freed': 'Se liberaron %s.',
 'cmp_nothing': 'No hace falta compactar (sobran %s).',
 'cmp_nospace': 'No se compacta: hace falta %s libre en el disco y hay %s.',
 'cmp_label': 'Compactando %s',
 'be_compacted_inplace': 'Compactado en el lugar: se liberaron %s (data.saf ahora pesa %s). Restaurar ya no '
                         'está disponible (se borró data.sah.bak).',
 'cmp_where': '¿Compactar en el mismo lugar?\n'
              '\n'
              'Sí = reescribe data.sah/data.saf acá mismo (sobran %s). Hace falta espacio libre para un .saf '
              'nuevo y después ya no se puede Restaurar.\n'
              'No = guardar la versión compactada en otro archivo.',
 'pl_title': 'Reproductor',
 'pl_volume': 'Volumen:',
 'pl_loop': 'Repetir',
 'pl_autoplay': 'Reproducir al elegir',
 'pl_unavailable': 'La reproducción de sonido está disponible en Windows.',
 'pl_error': 'No se pudo reproducir: %s',
 'btn_sdata': 'Editar SData',
 'sd_title': 'Editor de SData',
 'sd_pick': 'Seleccioná un archivo .SData de la lista (por ejemplo Item\\Item.SData).',
 'sd_encoding': 'Texto:',
 'sd_encrypted': 'cifrado (SEED)',
 'sd_plain': 'sin cifrar',
 'sd_save_sah': 'Guardar en data.sah',
 'sd_save_file': 'Guardar como archivo...',
 'sd_export_csv': 'Exportar CSV',
 'sd_import_csv': 'Importar CSV',
 'sd_dup': 'Duplicar fila',
 'sd_del': 'Borrar fila(s)',
 'sd_export_plain': 'Exportar descifrado...',
 'sd_import_plain': 'Reemplazar con archivo...',
 'sd_status': '%d de %d filas visibles  -  %d cambio(s) sin guardar  -  doble clic en una celda para '
              'editarla',
 'sd_fixed_rows': 'Esta tabla tiene una cantidad fija de filas (no se pueden agregar ni borrar).',
 'sd_del_confirm': '¿Borrar %d fila(s)?',
 'sd_csv_out': 'Exportadas %d filas a:\n%s',
 'sd_csv_in': 'Importado: %d valor(es) cambiados. Revisá y guardá.',
 'sd_csv_cols': 'Al CSV le faltan columnas: %s',
 'sd_csv_rows': 'La tabla tiene %d filas fijas y el CSV trae %d.',
 'sd_enc_lose': 'Cambiar la codificación vuelve a leer el archivo y se pierden los cambios sin guardar. '
                '¿Seguir?',
 'sd_close_unsaved': 'Hay cambios sin guardar. ¿Cerrar igual?',
 'sd_saved_to': 'Guardado en:\n%s',
 'sd_unsupported': 'Todavía no hay tabla para %s.\n'
                   'Podés exportarlo descifrado para usarlo en otra herramienta, y después volver a meterlo '
                   '(se cifra igual que el original).',
 'sd_enc_state': 'Cifrado: %s   -   tamaño descifrado: %d bytes',
 'yes': 'sí',
 'no': 'no',
 'sq_title': 'Generar SQL',
 'sq_rows': 'Filas:',
 'sq_changed': 'cambiadas (%d)',
 'sq_selected': 'seleccionadas (%d)',
 'sq_all': 'todas (%d)',
 'sq_mode': 'Modo:',
 'sq_upsert': 'Actualizar o agregar (no borra nada)',
 'sq_replace': 'Reemplazar toda la tabla',
 'sq_save': 'Guardar .sql...',
 'sq_copy': 'Copiar',
 'sq_copied': 'Copiado al portapapeles. Pegalo en SQL Server Management Studio y ejecutalo (F5).',
 'sq_exec': 'Ejecutar en el servidor...',
 'sq_trunc': 'vista recortada; el archivo y la copia van completos',
 'sq_count': '%d fila(s) - %d KB',
 'sq_hint': 'Para PS_GameDefs: Item.SData -> Items, Skill.SData/NpcSkill.SData -> Skills, Cash.SData -> '
            'ProductList. Los cambios del cliente y de la base tienen que coincidir. Reiniciá el servidor '
            'del juego después de aplicarlo.',
 'sq_warn_replace': 'CUIDADO: borra la tabla y la vuelve a cargar con el SData. Hacé una copia de la base '
                    'antes (Backup en SSMS).',
 'sq_no_pyodbc': 'Para ejecutar directo hace falta el paquete pyodbc (pip install pyodbc; el .exe ya lo '
                 'trae). Mientras tanto: Guardar .sql o Copiar, y ejecutalo en SQL Server Management Studio.',
 'sq_server': 'Servidor (IP\\instancia):',
 'sq_user': 'Usuario:',
 'sq_pass': 'Contraseña:',
 'sq_trusted': 'Autenticación de Windows',
 'sq_exec_hint': 'La contraseña no se guarda. El SQL Server de la máquina virtual tiene que aceptar '
                 'conexiones TCP (SQL Server Configuration Manager > TCP/IP habilitado, puerto 1433 abierto '
                 'en el firewall).',
 'sq_exec_confirm': '¿Ejecutar el script en %s (base PS_GameDefs)?',
 'sq_exec_ok': 'Listo: %d lote(s) ejecutados.',
 'sq_exec_err': 'Error: %s',
 'btn_convert': 'Convertir SData',
 'cv_title': 'Convertir SData',
 'cv_add_disk': 'Agregar del disco...',
 'cv_add_sah': 'Agregar todos los SData del data.sah',
 'cv_clear': 'Vaciar',
 'cv_action': 'Qué hacer (con los elegidos en la lista, o con todos si no elegís ninguno)',
 'cv_decrypt': 'Descifrar',
 'cv_encrypt': 'Cifrar',
 'cv_to_csv': 'SData → CSV',
 'cv_from_csv': 'CSV → SData',
 'cv_to_sql': 'SData → SQL',
 'cv_out': 'Carpeta de salida (y de los CSV):',
 'cv_put_sah': 'Meter los SData resultantes en el data.sah',
 'cv_hint': 'CSV → SData: usá el SData original de la lista y busca en la carpeta de salida su CSV con el '
            'mismo nombre que generó SData → CSV (Item.csv, Skill.csv...). Podés editar el CSV en Excel; si '
            'agregás o quitás filas, se agregan o quitan.',
 'cv_run': 'Convertir',
 'cv_need': 'Agregá archivos y elegí la carpeta de salida.',
 'cv_no_table': 'este archivo no tiene tabla (usá Descifrar/Cifrar)',
 'cv_put_done': 'Metiendo %d archivo(s) en el data.sah...',
 'cv_done': 'Terminado.',
 'cv_plain_note': 'en el cliente original este archivo va SIN cifrar; usá el descifrado si lo vas a meter al '
                  'data.sah',
 'dlg_src_delete': 'Archivos a borrar del data.sah (delete.lst, una ruta por línea: Item\\viejo.dds):',
 'p_dels': 'delete.lst: el parche borra %d archivo(s) del data.sah:\n  %s',
 'bk_deleted': 'lo borra el parche',
 'pf_badcomp': '%s usa una compresión que no se puede leer (tipo %d). Volvé a comprimir el parche como .zip '
               'normal (deflate).',
 'pf_backslash': 'rutas del zip con barra invertida (\\)',
 'pf_names': 'nombres distintos: %s %s (el estándar es update.sah / update.saf / delete.lst)',
 'pf_nopair': 'El parche trae un .sah o un .saf sin su pareja: está incompleto.',
 'pf_prefix': 'todo está dentro de la carpeta "%s" del zip',
 'pf_root': 'update.sah con la raíz con nombre ("%s")',
 'pf_version': 'update.sah con el campo versión distinto de 0 en %d archivo(s)',
 'pf_datadir': 'update.sah con todo dentro de una carpeta "data" (se saca)',
 'pf_dupes': 'update.sah con %d carpeta(s)/archivo(s) repetidos (se juntan)',
 'pf_outside': 'Parche dañado: %s (y %d en total) apunta fuera del .saf. No se aplicó nada.',
 'pf_crc': 'Parche dañado: %s no pasa la verificación del zip (bajado incompleto?).',
 'pf_badzip': '%s no es un parche válido (zip): %s',
 'pf_ok': '%s ya está en formato estándar.',
 'pf_fixed': 'Parche reparado: %s (el original quedó como .orig)\nSe arregló:\n%s',
 'pf_issues': 'Diferencias con el formato estándar (se arreglan al aplicar; fixpatch lo deja estándar):',
 'pv_info': '%s abierto (solo lectura): %d archivo(s) suelto(s), %d a borrar.',
 'pv_loose': 'Archivos sueltos (se copian a la carpeta del cliente):',
 'pv_title': '(parche, solo lectura)',
 'pv_readonly': 'Esto es un parche abierto para ver. Para cambiarlo, extraé lo que necesites y creá un '
                'parche nuevo.',
 'pv_fix_ask': '%s no está en formato estándar:\n'
               '%s\n'
               '\n'
               'El SAH Tool y el Shaiya Updater lo aplican igual, pero otros updaters pueden fallar. '
               '¿Repararlo ahora? (el original queda como .orig)',
 'e_nofile': 'No existe el archivo: %s',
 'p_upd_notexe': '%s no es un .exe.',
 'p_upd_published': 'Updater nuevo publicado: %s\n'
                    '%s: UpdaterVersion=%d (los jugadores lo bajan al abrir el updater)',
 'dlg_src_updater': 'ShaiyaUpdater.exe nuevo (opcional: se publica en updater\\ y los jugadores se '
                    'actualizan solos):',
 'upd_self_dl': 'Descargando el updater nuevo (versión %d)...',
 'upd_self_restart': 'Updater actualizado: se reinicia...',
 'upd_self_bad': 'El updater nuevo del servidor no es un .exe válido.',
 'btn_3d': 'Ver 3D',
 'm3d_title': 'Visor 3D',
 'm3d_pause': 'Pausa',
 'm3d_play': 'Animar',
 'm3d_spin': 'Girar solo',
 'm3d_effects': 'Efectos',
 'm3d_reset': 'Vista inicial',
 'm3d_png': 'Guardar PNG',
 'm3d_hint': 'Arrastrar: girar · Rueda: zoom · Doble clic: vista inicial',
 'm3d_rest': '(pose de reposo)',
 'm3d_none': 'Este archivo no tiene modelos que se puedan mostrar.',
 'm3d_norow': 'Esta fila no tiene modelo (vacía o la malla no está en el data.sah).',
 'm3d_cant': 'No se pudo mostrar en 3D.',
 'm3d_pick': 'Elegí un archivo .MON, .3DC, .3DO, .ITM, .MLT, .SMOD, .VANI, .3DE o .EFT de la lista.',
 'm3d_numpy': 'El visor 3D necesita numpy (pip install numpy). El .exe de build_exe.bat ya lo trae.',
 'm3d_dbl_hint': 'Modelo 3D\n\nDoble clic o "Ver 3D" para verlo girando.',
 'sd_tab_all': 'Todos',
 'cp_edit': 'Editar producto...',
 'cp_title': 'Producto',
 'cp_name': 'Nombre:',
 'cp_code': 'Código:',
 'cp_desc': 'Descripción:',
 'cp_bag': 'Bolsa:',
 'cp_cost': 'Precio:',
 'cp_icon': 'Icono:',
 'cp_items': 'Ítems del paquete (ItemID · cantidad)',
 'cp_browse': 'Buscar ítems...',
 'cp_use': 'Usar en la casilla',
 'cp_noitems': 'No se encontró Item\\Item.SData en el data.sah abierto.',
 'sd_3d_nosah': 'Abrí el SData desde el data.sah (doble clic en la lista) para ver los modelos.',
 'sd_3d_none': 'Esta fila no tiene modelo 3D (o su tabla de modelos no está en el data.sah).',
 'sd_sel_info': 'Archivo SData: %s\n\nDoble clic o "Editar SData" para abrirlo.',
 'mq_title': 'Mercader',
 'mq_edit': 'Editar mercader...',
 'mq_type': 'Tipo:',
 'mq_sell': 'Vende a:',
 'mq_welcome': 'Mensaje de bienvenida:',
 'mq_sold': 'Ítems que vende:',
 'mq_avail': 'Ítems disponibles (doble clic o << para agregar)',
 'mq_remove': 'Quitar',
 'mq_pick': 'Elegí un mercader en la pestaña Merchants.',
 'upd_self_dl_p': 'Descargando el updater nuevo (versión %d)  %s / %s  ·  %s/s  ·  faltan %s'}
