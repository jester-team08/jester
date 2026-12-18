"""SDD-UT-PLT-01 PersonaService.shareToTeam(persona, teamLibrary) - FR-PLT-23, FR-SET-15"""

from fakes import InMemoryPersonaRepository, InMemoryTestRepository, make_persona

from app.domain.persona import PersonaLibrary
from app.services.persona_service import PersonaService


def test_shared_copy_in_team_library_and_original_stays() -> None:
    tests = InMemoryTestRepository()
    service = PersonaService(InMemoryPersonaRepository(tests), tests)
    mine, team = PersonaLibrary(), PersonaLibrary()
    mert = make_persona("Curious Mert", openness=90)
    mert.save_to_library(mine)

    copy = service.share_to_team(mert, team)

    assert [p.name for p in team.list_personas()] == ["Curious Mert"]
    assert copy.id != mert.id
    assert copy.attributes() == mert.attributes()
    assert mert in mine.list_personas() and mert.library is mine
