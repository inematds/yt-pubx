"""A reserva da capa só existe se estiver definida em INEMA_IMAGEM_RESERVA (Nei, 22/12/2026)."""
import importlib.machinery, importlib.util, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
carregador = importlib.machinery.SourceFileLoader('ytpubx_reserva', str(RAIZ / 'yt-pubx'))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader('ytpubx_reserva', carregador)); carregador.exec_module(m)
import ia_motor


class Reserva(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.env = Path(self.d.name) / 'modelos.env'

    def tearDown(self):
        self.d.cleanup()

    def gera(self, linha):
        self.env.write_text(linha + '\n')
        amb = {k: v for k, v in os.environ.items() if not k.startswith('INEMA_')}
        with patch.dict(os.environ, {**amb, 'INEMA_MODELOS_ENV': str(self.env)}, clear=True), \
             patch.object(m, 'arte_codex', side_effect=RuntimeError('sem cota')), \
             patch.object(m, 'arte_reserva', side_effect=ZeroDivisionError) as r:
            try:
                m.gerar_thumb({}, {'imagem_reserva': {'url': 'http://x', 'modelo': 'y'}}, 'f', 'c', self.d.name)
            except Exception as e:
                return e, r

    def test_vazia_para_e_nao_chama_ninguem(self):
        e, r = self.gera('INEMA_IMAGEM_RESERVA=')
        self.assertIn('não há reserva definida', str(e)); r.assert_not_called()

    def test_ausente_tambem_para(self):
        e, r = self.gera('X=1'); self.assertIn('não há reserva definida', str(e)); r.assert_not_called()

    def test_definida_usa_o_modelo_da_variavel(self):
        e, r = self.gera('INEMA_IMAGEM_RESERVA=inemaimg:flux2-klein')
        self.assertIsInstance(e, ZeroDivisionError); self.assertEqual(r.call_args.args[2], 'flux2-klein')

    def test_agnes_pelo_inema_imagem(self):
        with patch.object(m, 'arte_agnes', side_effect=KeyError) as a:
            e, r = self.gera('INEMA_IMAGEM_RESERVA=agnes:agnes-image-2.1-flash')
        self.assertIsInstance(e, KeyError); self.assertEqual(a.call_args.args[2], 'agnes-image-2.1-flash'); r.assert_not_called()

    def test_motor_desconhecido(self):
        e, r = self.gera('INEMA_IMAGEM_RESERVA=outro:x'); self.assertIn('desconhecida', str(e)); r.assert_not_called()

    def test_ia_yaml_segue_as_variaveis_centrais(self):
        self.env.write_text('INEMA_CODEX_EXECUTOR=gpt-exec\nINEMA_CODEX_EXECUTOR_EFFORT=low\nINEMA_CODEX_IMAGEM=gpt-img\n')
        with patch.dict(os.environ, {'INEMA_MODELOS_ENV': str(self.env)}):
            e = ia_motor.carregar(RAIZ / 'ia.exemplo.yaml')['etapas']
        self.assertEqual((e['metadados']['modelo'], e['metadados']['esforco'], e['capa']['modelo'], e['capa']['esforco']),
                         ('gpt-exec', 'low', 'gpt-img', 'low'))

    def test_instalacao_nova_sem_modelos_env(self):
        with patch.dict(os.environ, {'INEMA_MODELOS_ENV': str(self.env.with_name('nao-existe'))}):
            e = ia_motor.carregar(RAIZ / 'ia.exemplo.yaml')['etapas']
        self.assertTrue(e['metadados']['modelo'].startswith('gpt-') and e['capa']['modelo'].startswith('gpt-'))


if __name__ == '__main__':
    unittest.main()
