import pytest
from web.tic_tac_toe import DifficultyLevelDoesNotExist, MoveIsTaken, NumberMustBeInRange, TicTacToe

X, O, _ = 'X', 'O', ''


@pytest.mark.parametrize('board, winner', [
    ([[X, X, X], [_, O, _], [O, _, _]], X),
    ([[O, X, _], [O, X, _], [O, _, X]], O),
    ([[X, O, _], [O, X, _], [_, _, X]], X),
    ([[X, X, O], [_, O, _], [O, _, X]], O),
    ([[X, O, X], [X, O, O], [O, X, X]], 'Tie'),
    ([[X, _, _], [_, _, _], [_, _, _]], None),
])
def test_victory_for(board: list[list[str]], winner: str | None) -> None:
    assert TicTacToe().victory_for(board) == winner


def test_invalid_level() -> None:
    with pytest.raises(DifficultyLevelDoesNotExist):
        TicTacToe(difficulty_level='Impossible')


def test_user_move() -> None:
    game = TicTacToe()
    game.user_move(1, 1)
    assert game.board[1][1] == X
    with pytest.raises(MoveIsTaken):
        game.user_move(1, 1)
    with pytest.raises(NumberMustBeInRange):
        game.user_move(3, 0)


@pytest.mark.parametrize('level', TicTacToe.levels)
def test_comp_move_takes_one_free_space(level: str) -> None:
    game = TicTacToe(difficulty_level=level)
    game.user_move(0, 0)
    game.comp_move()
    assert sum(row.count(O) for row in game.board) == 1
    assert game.board[0][0] == X


def test_comp_move_noop_when_over() -> None:
    board = [[X, X, X], [O, O, _], [_, _, _]]
    game = TicTacToe(board=board)
    game.comp_move()
    assert sum(row.count(O) for row in game.board) == 2


def test_unbeatable_wins_when_it_can() -> None:
    game = TicTacToe(board=[[O, O, _], [X, X, _], [X, _, _]], difficulty_level='Unbeatable')
    game.comp_move()
    assert game.board[0][2] == O


def test_unbeatable_blocks() -> None:
    game = TicTacToe(board=[[X, X, _], [_, O, _], [_, _, _]], difficulty_level='Unbeatable')
    game.comp_move()
    assert game.board[0][2] == O


def _play_all(game: TicTacToe) -> list[str]:
    """Every outcome of X playing every possible line vs the comp."""

    winner = game.victory_for(game.board)
    if winner:
        return [winner]
    results = []
    for row, col in game.free_spaces(game.board):
        g = TicTacToe(board=[r[:] for r in game.board], difficulty_level=game.difficulty_level)
        g.user_move(row, col)
        g.comp_move()
        results += _play_all(g)
    return results


def test_unbeatable_never_loses() -> None:
    assert X not in _play_all(TicTacToe(difficulty_level='Unbeatable'))
