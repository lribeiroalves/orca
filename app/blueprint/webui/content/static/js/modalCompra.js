import { atualizarFatura } from "./filtro_faturas.js";
import { exibirMensagem } from "./flash_messages.js";

function inputValorCompra(event) {
    let valorAtual = $(this).val();

    // Conta os sinais de menos: quantidade ímpar ativa o negativo, par volta para positivo
    // Isso permite digitar "-" em qualquer momento para alternar o sinal
    const qtdSinaisMenos = (valorAtual.match(/-/g) || []).length;
    const ehNegativo = qtdSinaisMenos % 2 !== 0;

    // Remove tudo que não for número
    let apenasNumeros = valorAtual.replace(/\D/g, '');

    // Evita NaN caso o usuário apague todo o conteúdo
    if (apenasNumeros === '') {
        apenasNumeros = '0';
    }

    // Trata os dígitos como centavos e divide por 100
    const valorNumerico = parseInt(apenasNumeros, 10) / 100;

    // Formata sempre com 2 casas decimais e vírgula
    let valorFormatado = valorNumerico.toFixed(2).replace('.', ',');

    // Aplica o sinal negativo se estiver ativo
    if (ehNegativo) {
        valorFormatado = '-' + valorFormatado;
    }

    $(this).val(valorFormatado);
}


function inputParcelaCompra(event) {
    let valorAtual = $(this).val();

    valorAtual = valorAtual.replace(/[^0-9]/g, '');

    if (valorAtual.length > 2) {
        valorAtual = valorAtual.substring(0, 2);
    }

    $(this).val(valorAtual);

    // Validações
    let msg = 'O número de parcelas deve ser entre 1 e 99.';
    let valorInt = parseInt(valorAtual, 10);
    if (valorInt < 1 || valorInt > 99) {
        this.setCustomValidity(msg);
    } else {
        this.setCustomValidity("");
    }
};

function inputDescCompra(event) {
    if (event.key === 'Enter') {
        event.preventDefault();
    }
};


function alterarMes(dataOriginal, mesesParaAdicionar) {
    // 1. Cria uma cópia da data para não modificar a original
    const novaData = new Date(dataOriginal.getTime());
    
    // 2. Trava o dia no dia 1 usando UTC para evitar problemas de fuso horário
    novaData.setUTCDate(1);
    
    // 3. Altera o mês usando UTC (o JS corrige o ano automaticamente aqui)
    novaData.setUTCMonth(novaData.getUTCMonth() + mesesParaAdicionar);
    
    return novaData;
}


function inputDataCompra(event) {
    let valorAtual = $(this).val();

    if (event.type == 'keydown') {
        if (event.key === '/') {
            event.preventDefault();
        } else if (event.key == 'Backspace') {
            if (valorAtual.slice(-1) === '/') {
                valorAtual = valorAtual.slice(0, -1);
            }
        }
    } else if (event.type == 'input') {
        // Deixa apenas numeros e barras
        valorAtual = valorAtual.replace(/[^0-9/]/g, '');
    
        // separa por barras quando dia e mes tem 2 caracteres
        if (valorAtual.length === 2 || valorAtual.length === 5){
            valorAtual += '/';
        }
        
        // garante que o ano tenha no maximo 4 caracteres
        const partes = valorAtual.split('/');
        if (partes.length === 3 && partes[2].length > 3) {
            valorAtual = valorAtual.substring(0, 10);
        }
        
        if (valorAtual.length === 10) {
            try {
                // 1. Divide a string "dd/mm/yyyy" pelas barras
                const partes = valorAtual.split('/'); // Ex: ["25", "10", "2026"]
                
                // 2. Garante que a string tinha o formato esperado com 3 partes
                if (partes.length !== 3) {
                    throw new Error('Formato incorreto. Use DD/MM/YYYY.');
                }

                // 3. Monta no formato ISO: "YYYY-MM-DD"
                const stringFormatada = `${partes[2]}-${partes[1]}-${partes[0]}`;
                
                // 4. Cria a data com a string corrigida
                const data = new Date(stringFormatada);

                // 5. Verifica se o JavaScript aceitou a data
                if (isNaN(data.getTime())) {
                    throw new Error('Data inválida.');
                }

                // O código abaixo garante que o dia/mês digitados são exatamente os reais.
                const diaDigitado = parseInt(partes[0], 10);
                const mesDigitado = parseInt(partes[1], 10);
                // data.getUTCDate evita problemas de fuso horário na validação
                if (data.getUTCDate() !== diaDigitado || (data.getUTCMonth() + 1) !== mesDigitado) {
                    throw new Error('Data não existe no calendário.');
                }

                // Se passou em tudo, limpa o erro de validação
                this.setCustomValidity("");

                // Construção dos choices de faturas
                const faturaAnterior = alterarMes(data, -1);
                const faturaSeguinte = alterarMes(data, 1);
                const mesAtual = data.getUTCMonth() + 1;
                const anoAtual = data.getUTCFullYear();
                const mesAnterior = faturaAnterior.getUTCMonth() + 1;
                const anoAnterior = faturaAnterior.getUTCFullYear();
                const mesSeguinte = faturaSeguinte.getUTCMonth() + 1;
                const anoSeguinte = faturaSeguinte.getUTCFullYear();
                const meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'];
                const options = `
                                <option value="${anoAnterior}${mesAnterior}">${meses[(mesAnterior-1) % 12]} - ${anoAnterior}</option>
                                <option value="${anoAtual}${mesAtual}">${meses[(mesAtual-1) % 12]} - ${anoAtual}</option>
                                <option value="${anoSeguinte}${mesSeguinte}">${meses[(mesSeguinte-1) % 12]} - ${anoSeguinte}</option>
                                `;

                $('#faturaCompra').empty().append(options);

                if (data.getUTCDate() >= 15) {
                    $('#faturaCompra option:last').prop('selected', true);
                } else {
                    $('#faturaCompra option').eq(1).prop('selected', true);
                }
            } catch (error) {
                this.setCustomValidity(error.message);
                $('#faturaCompra').empty().append('<option value="">Data Inválida!</option>');
            }
        } else if (valorAtual.length === 0) {
            $('#faturaCompra').empty().append('<option value="">...</option>');
        } else {
            $('#faturaCompra').empty().append('<option value="">Data Incompleta!</option>');
        }
    }

    $(this).val(valorAtual);
};

let userSelection = [];
let userNames = [];

function controlFakeSelect(userValue, userName) {
    let indexValue = userSelection.indexOf(userValue);
    let indexName = userNames.indexOf(userName);
    if (indexValue === -1) {
        userSelection.push(userValue);
        userNames.push(userName);
    } else {
        userSelection.splice(indexValue, 1);
        userNames.splice(indexName, 1);
    }
    if (userSelection.length === 1) {
        $('#fakeSelect').val(`${userNames[0]}`);
        $('#fakeSelect')[0].setCustomValidity("");
    }
    else if (userSelection.length > 1) {
        $('#fakeSelect').val(`${userSelection.length} Usuário(s)`);
        $('#fakeSelect')[0].setCustomValidity("");
    } else {
        $('#fakeSelect').val('Selecione...');
        $('#fakeSelect')[0].setCustomValidity("Campo obrigatório");
    }
}

$(function() {
    $('#valorCompra').on('input', inputValorCompra);
    $('#parcelaCompra').on('input', inputParcelaCompra);
    $('#descCompra').on('keydown', inputDescCompra);
    $('#dataCompra').on('input keydown', inputDataCompra);
    $('#fakeSelect')[0].setCustomValidity("Campo obrigatório");

    // Campo usuario do formulario
    $('#userOptions li span').on('click', function(event) {
        $(this).toggleClass('user-selected');
        const userValue = $(this).data('value');
        const userName = $(this).text();
        controlFakeSelect(userValue, userName);
        $('#userCompra').val(userSelection);
    });

    // botao de adicionar nova compra
    $('#btnNovaCompra').on('click', function(event) {
        $('#modalCompra').modal('show');
        $('#modalCompraLabel').text($(this).data('titulo'));
        $('#hashCompra').val(0);
        $('#formCompra')[0].reset();
        $('#faturaCompra').empty().append('<option value="">...</option>');
        $('#divTabelaCompra').hide();
        $('#btnCompraExcluir').hide();
        $('#divBotoesCompra').removeClass('justify-content-between justify-content-lg-evenly');
        $('#divBotoesCompra').addClass('justify-content-end');
        $('#userOptions li span').removeClass('user-selected');
        userNames = [];
        userSelection = [];
    })

    // Clicar em uma compra para edicao/remocao
    $('#tableBodyFaturas').on('click', 'tr', function(event) {
        $('#divTabelaCompra').show();
        $('#modalCompraLabel').text($(this).data('titulo'));
        $('#modalCompra').modal('show');
        $('#btnCompraExcluir').show();
        $('#divBotoesCompra').addClass('justify-content-between justify-content-lg-evenly');
        $('#divBotoesCompra').removeClass('justify-content-end');
        
        const hash = $(this).data('hash');
        const url = $('#tableBodyFaturas').data('url');
        const linha_id = $(this).data('id');
        
        const data = $(this).find('td').eq(1).text().trim();
        const parcelas = $(this).find('td').eq(6).text().split('/')[1].trim();
        $('#btnConfirmaExclusao').attr('data-hash', hash);
        
        $.ajax({
            url: url,
            method: 'GET',
            data: {hash: hash},
            success: function(resposta) {
                const linhas = resposta.data;
                let tableContent = '';

                for (let linha of linhas) {
                    if (Object.hasOwn(linha, 'usuarios')) {
                        continue;
                    }
                    const meses = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
                    const faturaFormatada = `${meses[linha.fatura_mes-1]} - ${linha.fatura_ano}`;
                    const valFormatado = parseFloat(linha['valor_parcela']).toLocaleString('pt-BR', { minimumFractionDigits: 2 });

                    tableContent += `
                    <tr>
                        <td class="text-center text-muted text-nowrap">
                            ${faturaFormatada}
                        </td>
                        <td class="text-center fw-medium text-nowrap">
                            R$ ${valFormatado}
                        </td>
                        <td class="text-center text-muted">
                            <small>${`${linha['parcelas']}`.slice(0, -2)} / ${Number(`${linha['parcelas']}`.slice(-2))}</small>
                        </td>
                    </tr>`;
                }
                $('#tableBodyCompras').html(tableContent);
            },
            error: function(resposta) {
                console.error(resposta.message);
            },
            complete: function(resposta) {
                if (resposta.responseJSON.status == 'success') {
                    const dados = resposta.responseJSON.data[1];
                    const usuarios = Object.entries(resposta.responseJSON.data[0]).slice(0, -1);
                    const idsUsuarios = Object.keys(resposta.responseJSON.data[0]).slice(0, -1);
                    userSelection = [];
                    userNames = [];
                    $('#userOptions li span').removeClass('user-selected');
                    for (const user of usuarios) {
                        $(`#opt${user[1]}`).addClass('user-selected');
                        controlFakeSelect(user[0], user[1]);
                    }
                    $('#userCompra').val(idsUsuarios);
                    $('#bancoCompra').val(dados.banco_id);
                    $('#categoriaCompra').val(dados.categoria_id);
                    $('#dataCompra').val(data);
                    $('#dataCompra').trigger('input');
                    $('#valorCompra').val(dados.valor_total);             
                    $('#valorCompra').trigger('input');
                    $('#descCompra').val(dados.descricao);
                    $('#hashCompra').val(dados.hash);
                    $('#parcelaCompra').val(parcelas);

                    $('#btnConfirmaExclusao').attr('data-id', linha_id);
                }
            }
        });
    });

    // submissao do formulario de compra 
    $('#formCompra').on('submit', function(event) {
        event.preventDefault();

        const dadosFormulario = $(this).serialize();
        const url = $(this).attr('action');

        const btn = $('#formCompraSubmit');
        const textoOriginal = btn.text();
        btn.prop('disabled', true).text('Enviando...');

        $.ajax({
            url: url,
            method: 'POST',
            data: dadosFormulario,
            success: function(resposta) {
                if (resposta.status === 'success') {
                    atualizarFatura(resposta.ano, resposta.mes, 'mes');
                    $('#modalCompra').modal('hide');
                    exibirMensagem('Compra Registrada/Atualizada com Sucesso!', 800);
                } else if (resposta.status === 'error') {
                    alert('Houve um erro!')
                } else {
                    alert('O servidor nao respondeu corretamente.')
                }
            },
            error: function(erro) {
                console.log("Erro na requisição:", erro);
                alert("Ocorreu um erro ao salvar a compra. Tente novamente.");
            },
            complete: function() {
                btn.prop('disabled', false).text(textoOriginal);
            }
        });
    });

    // botao de exclusao do formulario de compra
    $('#btnCompraExcluir').on('click', function() {
        $('#modalCompra').modal('hide');
        $('#modalExclusao').modal('show');
    });

    // modal de exclusao
    $('#modalExclusao').on('hidden.bs.modal', function() {
        if ($(this).data('ignorar-retorno') === true) {
            $(this).data('ignorar-retorno', false);
        } else {
            $('#modalCompra').modal('show');
        }
    });

    // botao de confirmacao de exclusao do formulario de exclusao
    $('#btnConfirmaExclusao').on('click', function() {
        const url = $(this).data('url');
        let hash = $(this).attr('data-hash');
        let id = $(this).attr('data-id');
        let parametros = {hash: hash, id: id};

        $.ajax({
            url: url,
            method: 'GET',
            data: parametros,
            success: function(resposta) {
                atualizarFatura(resposta.ano, resposta.mes, 'mes');
                exibirMensagem('Compra Excluída com Sucesso!', 1000)
            },
            error: function(resposta) {
                console.error(resposta);
            },
            complete: function(r) {
                const resposta = r.responseJSON;
                $('#modalExclusao').data('ignorar-retorno', true);
                $('#modalExclusao').modal('hide');
            }
        });
    });
});