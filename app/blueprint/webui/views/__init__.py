from flask import render_template, abort, redirect, url_for, jsonify, flash, request, send_from_directory
import os
from datetime import datetime
from dateutil.relativedelta import relativedelta
import random
import colorsys
import hashlib
import json

from app.ext.database import db
from app.ext.database.models import *
from app import get_base_path
from .forms import FormFiltroTabelas, FormEntradaSaida, FormExcluir, FormSaldos, FormCompra

base_path = get_base_path()


def consulta_banco(user=1, ano=1, mes=1) -> dict:
    try:
        periodo = datetime(ano, mes, 1)
        prev_periodo = periodo - relativedelta(months=1)
        next_periodo = periodo + relativedelta(months=1)

        entradas = db.session.scalars(db.select(Entradas).where(Entradas.ano == int(ano), Entradas.mes == int(mes), Entradas.user_id == int(user))).all()
        saidas = db.session.scalars(db.select(Saidas).where(Saidas.ano == int(ano), Saidas.mes == int(mes), Saidas.user_id == int(user))).all()
        saldos = db.session.scalars(db.select(Saldos).where(Saldos.ano == int(ano), Saldos.mes == int(mes), Saldos.user_id == int(user))).all()

        ano_ant = prev_periodo.year
        mes_ant = prev_periodo.month

        saldos_ant = db.session.scalars(db.select(Saldos).where(Saldos.ano == ano_ant, Saldos.mes == mes_ant, Saldos.user_id == int(user))).all()

        user_nome = db.session.scalars(db.select(Users).where(Users.id == user)).first()
        if user_nome:
            user_nome = user_nome.nome

        total_entradas = 0
        total_saidas = 0
        total_saldos = 0
        total_saldos_ant = 0 

        if entradas:
            total_entradas = sum(entrada.valor for entrada in entradas)
        if saidas:
            total_saidas = sum(saida.valor for saida in saidas)
        if saldos:
            total_saldos = sum(saldo.valor for saldo in saldos)
        if saldos_ant:
            total_saldos_ant = sum(saldo.valor for saldo in saldos_ant)

        # graficos
        labels_resultado = ['Entradas', 'Saidas']
        values_resultado = [total_entradas, total_saidas]
        labels_saldos = ['Mês Passado', 'Mês Atual']
        values_saldos = [total_saldos_ant, total_saldos]
    except Exception as e:
        print('Erro', e)
        return None

    return {
        'entrada': entradas,
        'saida': saidas,
        'saldo': saldos,
        'total_entrada': total_entradas,
        'total_saida': total_saidas,
        'total_saldo': total_saldos,
        'total_saldo_ant': total_saldos_ant,
        'labels_resultado': labels_resultado,
        'values_resultado': values_resultado,
        'labels_saldo': labels_saldos,
        'values_saldo': values_saldos,
        'user': user_nome,
        'user_id': user,
        'prev_mes': prev_periodo.month,
        'prev_ano': prev_periodo.year,
        'next_mes': next_periodo.month,
        'next_ano': next_periodo.year
    }


def indexView():
    exist_users = db.session.scalars(db.select(Users)).first()
    exist_bancos = db.session.scalars(db.select(Bancos)).first()
    exist_categorias = db.session.scalars(db.select(Categorias)).first()

    verificacao = False
    for k, v in {'users': exist_users, 'bancos': exist_bancos, 'categorias': exist_categorias}.items():
        if not v:
            flash(f'Tabela {k.capitalize()} vazia!')
            verificacao = True
            
    if verificacao:
        return redirect(url_for('admin.index'))
    
    return render_template('index.html')


def tabelasView():
    form_filtros = FormFiltroTabelas()
    form_entrada_saida = FormEntradaSaida()
    form_excluir = FormExcluir()
    form_saldos = FormSaldos()

    req_ano = request.args.get('ano', type=int)
    req_mes = request.args.get('mes', type=int)
    req_user = request.args.get('user', type=int)
    req_aba = request.args.get('aba', type=str)
    if not req_aba:
        req_aba = 'entrada'

    if req_ano and req_mes and req_user:
        dados = consulta_banco(req_user, req_ano, req_mes)
    else:
        first_user = db.session.scalars(db.select(Users)).first().id
        dados = consulta_banco(first_user, datetime.now().year, datetime.now().month)

    return render_template('tabelas.html', form_filtros=form_filtros, formInOut=form_entrada_saida, formExcluir=form_excluir, formSaldo=form_saldos, entradas=dados['entrada'], saidas=dados['saida'], saldos=dados['saldo'], user=dados['user'], user_id=dados['user_id'], ano=req_ano if req_ano else str(datetime.now().year), mes=f'{req_mes:02}' if req_mes else f'{datetime.now().month:02}', total_entradas=dados['total_entrada'], total_saidas=dados['total_saida'], total_saldos=dados['total_saldo'], prev_mes=dados['prev_mes'], prev_ano=dados['prev_ano'], next_mes=dados['next_mes'], next_ano=dados['next_ano'], aba=req_aba, labels_es=dados['labels_resultado'], values_es=dados['values_resultado'], labels_p=dados['labels_saldo'], values_p=dados['values_saldo'])


def copiar_mes_anterior():
    try:
        ano = int(request.args['ano'])
        ano_prev = int(request.args['ano_prev'])
        mes = int(request.args['mes'])
        mes_prev = int(request.args['mes_prev'])
        user = int(request.args['user'])
        aba = request.args['aba']
    except Exception as err:
        print(err)
        abort(400)

    error_msg = None

    match aba:
        case 'entrada':
            stmt = (
                db.select(Entradas)
                .where(Entradas.ano == ano_prev,
                       Entradas.mes == mes_prev,
                       Entradas.user_id == user)
            )
            data_prev = db.session.scalars(stmt).all()
            if data_prev:
                for item in data_prev:
                    new_data = Entradas()
                    new_data.ano = ano
                    new_data.mes = mes
                    new_data.descricao = item.descricao
                    new_data.valor = 0
                    new_data.user_id = user

                    db.session.add(new_data)
            else:
                error_msg = 'NEnhuma entrada encontrada no mes anterior'
        case 'saida':
            stmt = (
                db.select(Saidas)
                .where(Saidas.ano == ano_prev,
                        Saidas.mes == mes_prev,
                        Saidas.user_id == user)
            )
            data_prev = db.session.scalars(stmt).all()
            if data_prev:
                for item in data_prev:
                    new_data = Saidas()
                    new_data.ano = ano
                    new_data.mes = mes
                    new_data.descricao = item.descricao
                    new_data.valor = 0
                    new_data.user_id = user

                    db.session.add(new_data)
            else:
                error_msg = 'Nenhuma saída encontrada no mes anterior'
        case 'saldo':
            stmt = (
                db.select(Saldos)
                .where(Saldos.ano == ano_prev,
                        Saldos.mes == mes_prev,
                        Saldos.user_id == user)
            )
            data_prev = db.session.scalars(stmt).all()
            if data_prev:
                for item in data_prev:
                    new_data = Saldos()
                    new_data.ano = ano
                    new_data.mes = mes
                    new_data.valor = 0
                    new_data.user_id = user
                    new_data.banco_id = item.banco_id

                    db.session.add(new_data)
            else:
                error_msg = 'Nenhum saldo encontrado no mes anterior'
        case _:
            abort(400)

    if error_msg: flash(error_msg)

    db.session.commit()

    return redirect(url_for('webui.tabelasView', ano=ano, mes=mes, user=user, aba=aba))


def filtroTabelasForm():
    form = FormFiltroTabelas()
    ano, mes, user = (None, None, None)
    aba = 'entrada'

    if form.validate_on_submit():
        ano = int(form.ano.data)
        mes = int(form.mes.data)
        user = int(form.user.data)
        aba = form.tipo.data.split('-')
        
        if len(aba) > 1 and aba[1] == 'p':
            usuarios = db.session.scalars(db.select(Users.id)).all()
            index = usuarios.index(user)
            user = usuarios[(index + 1) % len(usuarios)]

        aba = aba[0] if aba else 'entrada'

    else:
        flash(form.errors)

    return redirect(url_for('webui.tabelasView', ano=ano, mes=mes, user=user, aba=aba))


def entradaSaidaForm():
    form = FormEntradaSaida()
    aba = ''

    if form.validate_on_submit():
        if form.form_name.data == 'entrada':
            try:
                id = int(form.idInOut.data)
                if not id:
                    # NOVA ENTRADA
                    nova_entrada = Entradas(ano=int(form.ano.data), mes=int(form.mes.data), descricao=form.desc.data, valor=float(form.valor.data.replace(',', '.')), user_id=int(form.user.data))
                    db.session.add(nova_entrada)
                    flash('Entrada registrada com sucesso.')
                    aba = 'entrada'
                else:
                    # EDIÇÃO
                    entrada = db.session.scalars(db.select(Entradas).where(Entradas.id == id)).first()
                    if not entrada:
                        flash('Essa entrada não existe.')
                        return redirect(url_for('webui.indexView'))
                    else:
                        entrada.ano = int(form.ano.data)
                        entrada.mes = int(form.mes.data)
                        entrada.descricao = form.desc.data
                        entrada.valor = float(form.valor.data.replace(',', '.'))
                        entrada.user_id = int(form.user.data)
                        flash('Entrada editada com sucesso.')
                        aba = 'entrada'
                db.session.commit()
            except Exception as err:
                flash(f'Erro no Formulario: {err}')
                return redirect(url_for('webui.indexView'))
        elif form.form_name.data == 'saida':
            try:
                id = int(form.idInOut.data)
                if not id:
                    # NOVA SAIDA
                    nova_saida = Saidas(ano=int(form.ano.data), mes=int(form.mes.data), descricao=form.desc.data, valor=float(form.valor.data.replace(',', '.')), user_id=int(form.user.data))
                    db.session.add(nova_saida)
                    flash('Saida registrada com sucesso.')
                    aba = 'saida'
                else:
                    # EDIÇÃO
                    saida = db.session.scalars(db.select(Saidas).where(Saidas.id == id)).first()
                    if not saida:
                        flash('Essa saída não existe.')
                        return redirect(url_for('webui.indexView'))
                    else:
                        saida.ano = int(form.ano.data)
                        saida.mes = int(form.mes.data)
                        saida.descricao = form.desc.data
                        saida.valor = float(form.valor.data.replace(',', '.'))
                        saida.user_id = int(form.user.data)
                        flash('Saida editada com sucesso.')
                        aba = 'saida'
                db.session.commit()
            except Exception as err:
                flash(f'Erro no Formulario: {err}')
                return redirect(url_for('webui.indexView'))
        else:
            flash('Erro no Formulario')
            return redirect(url_for('webui.indexView'))
    else:
        flash(form.errors)
        return redirect(url_for('webui.indexView'))

    return redirect(url_for('webui.tabelasView', ano=int(form.ano.data), mes=int(form.mes.data), user=int(form.user.data), aba=aba))


def excluirForm():
    form = FormExcluir()
    aba = ''

    try:
        match form.tipoExcluir.data:
            case 'entrada':
                entrada = db.session.scalars(db.select(Entradas).where(Entradas.id == int(form.idExcluir.data))).first()
                db.session.delete(entrada)
                aba = 'entrada'
                flash('Entrada apagada com sucesso.')
            case 'saida':
                saida = db.session.scalars(db.select(Saidas).where(Saidas.id == int(form.idExcluir.data))).first()
                db.session.delete(saida)
                aba = 'saida'
                flash('Saida apagada com sucesso.')
            case 'saldo':
                saldo = db.session.scalars(db.select(Saldos).where(Saldos.id == int(form.idExcluir.data))).first()
                db.session.delete(saldo)
                aba = 'saldo'
                flash('Saldo apagado com sucesso.')
            case _:
                raise Exception('Houve um Erro de Tipo.')

        db.session.commit()

    except Exception as Err:
        flash(f'Erro: {Err}')
        return redirect(url_for('webui.indexView'))

    return redirect(url_for('webui.tabelasView', ano=int(form.anoExcluir.data), mes=int(form.mesExcluir.data), user=int(form.userExcluir.data), aba=aba))


def saldosForm():
    form = FormSaldos()
    aba='saldo'

    try:
        if form.validate_on_submit():
            id = abs(int(form.idSaldo.data))
            ano = int(form.anoSaldo.data)
            mes = int(form.mesSaldo.data)
            user = int(form.userSaldo.data)
            banco = int(form.bancoSaldo.data)
            valor = float(form.valorSaldo.data.replace(',', '.'))
            if not id:
                # NOVO SALDO
                novo_saldo = Saldos()
                novo_saldo.ano = ano
                novo_saldo.mes = mes
                novo_saldo.valor = valor
                novo_saldo.user_id = user
                novo_saldo.banco_id = banco

                db.session.add(novo_saldo)
                flash('Novo Saldo Registrado com Sucesso.')
            else:
                # EDIÇÃO DE SALDO
                saldo = db.session.scalars(db.select(Saldos).where(Saldos.id == id)).first()
                if saldo:
                    saldo.ano = ano
                    saldo.mes = mes
                    saldo.valor = valor
                    saldo.user_id = user
                    saldo.banco_id = banco

                    flash('Saldo Editado com suceso.')
                else:
                    raise Exception('Saldo não encontrado.')

            db.session.commit()
        else:
            raise Exception('Formulário não validado!')
    except Exception as Err:
        flash(f'ERRO: {Err}')
        return redirect(url_for('webui.indexView'))

    return redirect(url_for('webui.tabelasView', ano=int(form.anoSaldo.data), mes=int(form.mesSaldo.data), user=int(form.userSaldo.data), aba=aba))


def faturasView():
    form_compra = FormCompra()
    return render_template('faturas.html', formCompra=form_compra)


def gerar_cores_aleatorias(usuarios):
    if not usuarios:
        return []

    n = len(usuarios)

    cores = {}

    matiz_inicial = random.random()

    salto = 1.0 / n

    for i, id in enumerate(usuarios):
        matiz = (matiz_inicial + i*salto) % 1.0
        saturacao = 0.8
        brilho = 0.9

        r_float, g_float, b_float = colorsys.hsv_to_rgb(matiz, saturacao, brilho)
        r = int(r_float * 255)
        g = int(g_float * 255)
        b = int(b_float * 255)

        luminosidade = (r * 299 + g * 587 + b * 114) / 1000

        cor_formatada = f'rgb({r}, {g}, {b})'
        cor_texto = "black" if luminosidade > 128 else "white"

        cores[id] = [cor_formatada, cor_texto]
        
    return cores



def faturasRequest():
    ano = request.args.get('ano')
    mes = request.args.get('mes')
    tipo = request.args.get('tipo')

    meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']

    if not ano or not mes:
        abort(400)
    else:
        try:
            ano = int(ano)
            mes= int(mes)
        except:
            abort(400)

    resposta = {}

    faturas = db.session.scalars(db.select(Faturas).where(Faturas.compras.any())).all()

    if faturas:
        resposta['anos'] = list(set([f.ano for f in faturas]))
        resposta['meses'] = list(set([meses[f.mes - 1] for f in faturas if f.ano == ano]))

        if tipo == 'mes':
            compras = db.session.scalars(db.select(Compras).join(Compras.fatura).where(Faturas.ano == ano, Faturas.mes == mes).order_by(Compras.data.desc())).all()
            usuarios = list(set([c.user_id for c in compras]))

            if compras:
                lista_cores = gerar_cores_aleatorias(usuarios)

                users = {}
                for c in compras:
                    if c.user_id in users.keys():
                        next
                    users[c.user_id] = [c.user.nome, lista_cores[c.user_id][0], lista_cores[c.user_id][1]]
                resposta['users'] = users
                bancos = {}
                for c in compras:
                    if c.banco_id in bancos.keys():
                        next
                    bancos[c.banco_id] =[c.banco.nome]
                for b in bancos:
                    bancos[b].append(sum([c.valor_parcela for c in compras if c.banco_id == b]))
                resposta['bancos'] = bancos
                resposta['total_fatura'] = sum([c.valor_parcela for c in compras])
                resposta['total_por_usuario'] = [sum([c.valor_parcela for c in compras if c.user_id == u]) for u in users]
                resposta['dados'] = [c.to_dict() for c in compras]

        elif tipo == 'ano':
            pass
        else:
            abort(400)
    else:
        abort(400)

    return jsonify(resposta)


def consulta_fatura(ano, mes, acrescimo):
    data = datetime(ano, mes, 1) + relativedelta(months=acrescimo)
    fatura = db.session.scalars(db.select(Faturas).where(Faturas.ano == data.year, Faturas.mes == data.month)).first()

    if fatura:
        return fatura.id
    else:
        nova_fatura = Faturas()
        nova_fatura.mes = data.month
        nova_fatura.ano = data.year

        db.session.add(nova_fatura)
        db.session.flush()

        return nova_fatura.id


def nova_compra(dados:dict, hashcode: str):
    for i in range(dados['parcelas']):
        fatura = consulta_fatura(dados['ano_fatura'], dados['mes_fatura'], i)

        if fatura:
            for id in dados['user']:
                nova_compra = Compras()
                nova_compra.valor_total = dados['valor']
                nova_compra.valor_parcela = dados['valor'] / dados['parcelas'] / len(dados['user'])
                nova_compra.descricao = dados['desc']
                nova_compra.parcelas = int(f"{i+1}{dados['parcelas']:02}")
                nova_compra.data = dados['data']
                nova_compra.hash = hashcode
                nova_compra.user_id = id
                nova_compra.banco_id = dados['banco']
                nova_compra.categoria_id = dados['categoria']
                nova_compra.fatura_id = fatura
                db.session.add(nova_compra)
        else:
            raise Exception('Não foi possível verificar a fatura!')


def comprasForm():
    form = FormCompra()

    try:
        if form.validate_on_submit():
            dados = {
            'user': form.userCompra.data,
            'banco': int(form.bancoCompra.data),
            'categoria': int(form.categoriaCompra.data),
            'data': datetime.strptime(form.dataCompra.data, '%d/%m/%Y'),
            'mes_fatura': int(form.faturaCompra.data[4:]),
            'ano_fatura': int(form.faturaCompra.data[:4]),
            'valor': float(form.valorCompra.data.replace(',', '.')),
            'parcelas': int(form.parcelaCompra.data),
            'desc': form.descCompra.data,
            'hash': form.hashCompra.data,
            }

            string_padronizada = json.dumps(dados, sort_keys=True, default=str)
            hashcode = hashlib.sha256(string_padronizada.encode('utf-8')).hexdigest()

            if dados['hash'] == '0':
                # Nova Compra
                if db.session.scalars(db.select(Compras).where(Compras.hash == hashcode)).first():
                    raise Exception('Essa compra já existe!')
                else:
                    nova_compra(dados, hashcode)
            else:
                # Editar Compra
                compras_edicao = db.session.scalars(db.select(Compras).where(Compras.hash == dados['hash'])).all()
                for c in compras_edicao:
                    db.session.delete(c)
                db.session.flush()

                if db.session.scalars(db.select(Compras).where(Compras.hash == hashcode)).first():
                    raise Exception('Os novos dados ja existem em outra compra!')
                else:
                    nova_compra(dados, hashcode)
            
            db.session.commit()
            
            return jsonify({
                'status': 'success',
                'message': 'Operação realizada com sucesso.',
                'mes': dados['mes_fatura'],
                'ano': dados['ano_fatura']
            })
        else:
            raise Exception('Formulário não validado.')
    except Exception as err:
        print(err)
        return jsonify({
            'status': 'error',
            'mensagem': f'{err}'
        })


def requestCompras():
    hash = request.args['hash']
    if hash:
        compras = db.session.scalars(db.select(Compras).where(Compras.hash == hash)).all()
        users = {str(c.user_id): c.user.nome.capitalize() for c in compras}
        users['usuarios'] = True;
        data = [c.to_dict() for c in compras]
        data.insert(0, users)
        if compras:
            return jsonify({
                'status': 'success',
                'message': 'ok',
                'data': data
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Nenhuma compra encontrada para esse hash',
                'data': None
            })
    else:
        return jsonify({
            'status': 'error',
            'message': 'Nenhum hash recebido',
            'data': None
        })


def excluirCompras():
    try:
        hash = request.args['hash']
        id = int(request.args['id'])
        if hash and hash != '0' and id:
            compras = db.session.scalars(db.select(Compras).where(Compras.hash == hash)).all()
            if compras:
                dict_compras = [c.to_dict() for c in compras]
                mes, ano = [[c.fatura.mes, c.fatura.ano] for c in compras if c.id == id][0]
                for c in compras:
                    db.session.delete(c)
                db.session.commit()
                return jsonify({
                    'status': 'success',
                    'message': 'Compras encontradas e removidas',
                    'data': dict_compras,
                    'mes': mes,
                    'ano': ano
                })
            else:
                return jsonify({
                    'status': 'error',
                    'message': 'Nenhum compra encontrada com esse hash',
                    'data': None,
                })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Nenhum hash ou ID foi recebido',
                'data': None
            })
    except Exception as err:
        return jsonify({
            'status': 'error',
            'message': f'Erro: {err}',
            'data': None
        })


def graficosView():
    return render_template('graficos.html')






# Rota para servir o Manifest na raiz do site
def serve_manifest():
    static_images_dir = os.path.join(base_path, 'static', 'images')
    return send_from_directory(static_images_dir, 'site.webmanifest', mimetype='application/manifest+json')

# Rota para servir o Service Worker na raiz do site (Obrigatório para o escopo do PWA)
def serve_sw():
    static_js_dir = os.path.join(base_path, 'static', 'js')
    return send_from_directory(static_js_dir, 'sw.js', mimetype='application/javascript')