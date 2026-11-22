"""Textos en English. Para agregar un idioma: copiar este archivo, traducir los valores
y sumarlo a LANGS en sahtool/i18n.py."""
NAME = 'English'

STR = {'nav_title': 'Folders and files',
 'btn_leer': 'Read',
 'box_files': 'Files',
 'box_dirs': 'Dirs',
 'box_total': 'Total',
 'box_extr': 'Extracted',
 'btn_unpack': 'Unpack',
 'btn_add': 'Add',
 'btn_replace': 'Replace',
 'btn_pack': 'Pack',
 'btn_compact': 'Compact',
 'btn_restore': 'Restore',
 'btn_extract_sel': 'Extract File(s)/Folder(s)',
 'btn_delete': 'Delete File(s)/Folder(s)',
 'tg_nav': 'Folder tree',
 'tg_view': 'Viewer',
 'lang_lbl': 'Language:',
 'search': 'Search:',
 'legend': ' Add / Replace --> goes to the end of the .saf and the .sah points to it (no size limit)\n'
           ' Delete --> removed from the index; the data stays in the .saf until you use Compact\n'
           ' Before the first change data.sah.bak is saved --> Restore brings everything back',
 'col_file': 'File',
 'viewer_hint': 'Select an image (.dds .tga .bmp .png .jpg) or a text file from the list',
 'ign_alpha': 'Ignore transparency (alpha)',
 'loading': 'Loading...',
 'cant_show': 'Cannot display:\n',
 'status_init': "Press 'Read' to open a data.sah.",
 'progress': '%.1f%%  -  %d/%d files  -  %s',
 'link_title': 'Link',
 'link_fail': 'Could not open the browser.',
 'loaded': 'Read: %s   (%s in the .saf)',
 'matches': '%d matches of %d',
 'showing_all': 'Showing all %d records',
 'patched': ' - PATCHED (.bak exists)',
 'need_sah': "First press 'Read' and choose a data.sah.",
 'pick_sah': 'Choose data.sah',
 'ft_all': 'All',
 'unpack_dir': 'Folder to unpack into',
 'unpack_done': 'Unpacking finished !!!\n\n',
 'sel_item': 'Select a file or a folder from the list.',
 'extract_dir': 'Folder to extract to: %s',
 'n_items': '%d items',
 'extract_done': 'Extraction finished !!!\n\n',
 'pack_dir': "Folder to pack (the 'data' folder)",
 'save_sah': 'Save .sah as (the .saf is created next to it)',
 'rep_sel': 'Select a file from the list.',
 'rep_one': 'Select a single file to replace.',
 'rep_isdir': 'That is a folder, choose a file.',
 'rep_pick': 'File that will replace: %s',
 'rep_confirm': 'Replace inside %s:\n'
                '\n'
                '  %s\n'
                '\n'
                'with:\n'
                '\n'
                '  %s\n'
                '\n'
                'The new file is appended to the end of the .saf (the first time data.sah.bak is saved so '
                'you can Restore).\n'
                '\n'
                'Continue?',
 'rep_status': 'Replaced: %s',
 'add_need_dir': 'Select the destination folder in the list (or a file inside it) and press Add again.',
 'add_ask': 'Destination inside the .sah:\n  %s\n\nYes = choose files\nNo = choose a folder\nCancel = exit',
 'add_files': 'Files to add to %s',
 'add_folder': 'Folder to add to %s',
 'add_conflict': '%d file(s) with the same name already exist:\n'
                 '\n'
                 '%s\n'
                 '\n'
                 'Yes = replace them\n'
                 'No = skip them (do not add those)\n'
                 'Cancel = cancel everything',
 'add_none': 'There are no files to add.',
 'del_sel': 'Select the files or folders to delete.',
 'del_root': 'The root folder cannot be deleted.',
 'del_confirm': 'You are about to DELETE from the index (.sah):\n'
                '\n'
                '%s\n'
                '\n'
                '(%d file(s) and %d folder(s) in total, including folder contents).\n'
                '\n'
                'The data stays in the .saf until Compact; Restore brings it back.\n'
                '\n'
                'Continue?',
 'cmp_save': 'Save the compacted .sah as (must be another file)',
 'cmp_same': 'Choose another name or folder: cannot compact onto the same file.',
 'rst_confirm': 'Bring %s and its .saf back to the original state (before the first change)?\n'
                '\n'
                'ALL changes made since then will be lost.',
 'e_notsah': "Not a Shaiya .sah (missing 'SAH' signature; it may be encrypted).",
 'e_trunc': 'The .sah is truncated or corrupt.',
 'e_nosaf': 'Cannot find the .saf next to %s',
 'e_range': 'Entry outside the .saf (wrong or truncated .saf): %s',
 'e_filetrunc': 'The .saf ended unexpectedly while reading %s',
 'e_nofolder': 'Folder does not exist: %s',
 'e_nobak': 'There is no backup (data.sah.bak) from a previous change.',
 'c_warn_hdr': 'Warning: the header says %d files but the index has %d.',
 'c_outside': 'Warning: %d files point outside the .saf (this .saf does not match this .sah or is '
              'incomplete).',
 'be_unpacked': 'Unpacked %d files into %s',
 'be_extracted': 'Extracted %d files into %s',
 'be_skipped': 'Skipped (outside the .saf): %d',
 'be_backup': 'Backup copy: %s',
 'be_modified': 'Added: %d new files, replaced: %d, deleted: %d files.',
 'be_created': 'Created %s + .saf: %d files, %d folders, %s',
 'be_compacted': 'Compacted into %s + .saf: %s (was %s).\nTo use it, rename it to data.sah / data.saf.',
 'be_restored': 'Restored to the original: %s',
 'be_crc': "'extra' field = CRC32 in %d of %d sample files.",
 'c_files_n': 'files',
 'c_list_sum': '\n%d files, %d folders, %s',
 'c_menu_title': '=== SAH Tool - Shaiya ===',
 'c_m1': '1) List the contents of a .sah',
 'c_m2': '2) Unpack a .sah/.saf into a folder',
 'c_m3': '3) Pack a folder into a .sah/.saf',
 'c_m4': '4) Compact (rewrite without leftovers)',
 'c_m5': '5) Restore to the original',
 'c_m6': '6) Idioma / Language / Idioma',
 'c_m0': '0) Exit',
 'c_opt': 'Option: ',
 'c_sah_path': '.sah path: ',
 'c_outdir': 'Output folder: ',
 'c_srcdir': 'Source folder: ',
 'c_sah_new': 'New .sah (e.g. new\\data.sah): ',
 'c_overwrite': 'Already exists, overwrite? (y/n): ',
 'c_sure': 'Sure? (y/n): ',
 'c_lang_ask': 'Language (es/pt/en): ',
 'c_notfound': 'Not found in the .sah: %s'}
