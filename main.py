import requests

LEAGUE_ID = #ADD LEAGUE ID HERE


def get_gameweek():
    url = "https://draft.premierleague.com/api/bootstrap-static"
    response = requests.get(url)
    data = response.json()
    current_gameweek = data["events"]["current"]
    return current_gameweek


def get_bootstrap_data():
    url = "https://draft.premierleague.com/api/bootstrap-static"
    response = requests.get(url)
    data = response.json()
    return data


def get_league():
    url = f"https://draft.premierleague.com/api/league/{LEAGUE_ID}/details"
    response = requests.get(url)
    data = response.json()
    return data


def get_teams(manager_info, gameweek):
    all_teams = {}
    for manager, vals in manager_info.items():
        entry_id = vals["entry_id"]
        url = f"https://draft.premierleague.com/api/entry/{entry_id}/event/{gameweek}"
        response = requests.get(url)
        data = response.json()

        all_teams[manager] = data
    return all_teams


def get_gameweek_data(gameweek):
    url = f"https://draft.premierleague.com/api/event/{gameweek}/live"
    response = requests.get(url)
    return response.json()


def get_manager_info(league_data):
    manager_dict = {}
    for manager in league_data["league_entries"]:
        unique_id = manager["id"]
        manager_dict[unique_id] = {
            "name": manager["player_first_name"] + " " + manager["player_last_name"],
            "entry_id": manager["entry_id"],
            "team_name": manager["entry_name"],
        }
    return manager_dict


# p1 is always at home
def get_current_gameweek_standings(league_data, gameweek, manager_info):
    results = {}

    for manager in manager_info:
        match_week_results = []
        results[manager] = {
            "points": 0,
            "score": 0,
            "home": None,
            "opponent": "",
            "outcome": None,
        }

    for entry in league_data["matches"]:
        if entry["event"] == gameweek:
            player_one = entry["league_entry_1"]
            player_one_score = entry["league_entry_1_points"]
            player_two = entry["league_entry_2"]
            player_two_score = entry["league_entry_2_points"]

            results[player_one]["points"] = player_one_score
            results[player_one]["home"] = True
            results[player_one]["opponent"] = manager_info[player_two]["name"]
            results[player_two]["points"] = player_two_score
            results[player_two]["home"] = False
            results[player_two]["opponent"] = manager_info[player_one]["name"]

            if entry["finished"]:
                if player_one_score > player_two_score:
                    results[player_one]["outcome"] = "won"
                    results[player_two]["outcome"] = "lost"
                    results[player_one]["score"] = 3
                elif player_two_score > player_one_score:
                    results[player_one]["outcome"] = "lost"
                    results[player_two]["outcome"] = "won"
                    results[player_two]["score"] = 3
                else:
                    results[player_one]["score"] = 1
                    results[player_two]["score"] = 1
                    results[player_one]["outcome"] = "draw"
                    results[player_two]["outcome"] = "draw"

    return results


def get_player_info(teams_data, gameweek_data):
    results = {}
    gameweek_players = {}
    for manager, data in teams_data.items():
        results[manager] = {"gameWeekPlayers": [], "gameWeekSubs": [], "subsMade": []}

        for pick in data["picks"]:
            player_id = str(pick["element"])
            if pick["position"] > 11:
                results[manager]["gameWeekSubs"].append(player_id)
            else:
                results[manager]["gameWeekPlayers"].append(player_id)

            # goals
            if player_id in gameweek_data["elements"]:
                player_goals = gameweek_data["elements"][player_id]["stats"][
                    "goals_scored"
                ]
                player_total_points = gameweek_data["elements"][player_id]["stats"][
                    "total_points"
                ]
                gameweek_players[player_id] = {
                    "goals": player_goals,
                    "points": player_total_points,
                }

        # actual subs
        for sub in data.get("subs", []):
            results[manager]["subsMade"].append(sub)

    return results, gameweek_players


def convert_position(position_id):
    positions = {1: "Goalkeeper", 2: "Defender", 3: "Midfielder", 4: "Forward"}
    return positions[position_id]


def get_player_names(player_info, bootstrap_data):
    player_details = {}
    for player in bootstrap_data["elements"]:
        player_id = str(player["id"])
        name = f"{player['first_name']} {player['second_name']}"
        player_details[player_id] = {
            "name": name,
            "position": convert_position(player["element_type"]),
        }

    results = player_info.copy()

    for player_id in player_info:
        player = player_details.get(str(player_id))
        results[player_id] = {
            "name": player["name"],
            "goals": player_info[player_id]["goals"],
            "points": player_info[player_id]["points"],
            "position": player["position"],
        }

    return results


def get_full_season_standings(league_data, manager_info):
    stats = {}
    for unique_id in manager_info:
        stats[unique_id] = {
            "wins": 0,
            "losses": 0,
            "total_points": 0,
            "total_score": 0,
        }

    for entry in league_data["matches"]:
        if entry["finished"]:
            player_one = entry["league_entry_1"]
            player_one_score = entry["league_entry_1_points"]
            player_two = entry["league_entry_2"]
            player_two_score = entry["league_entry_2_points"]

            stats[player_one]["total_points"] += player_one_score
            stats[player_two]["total_points"] += player_two_score

            if player_one_score > player_two_score:
                stats[player_one]["wins"] += 1
                stats[player_two]["losses"] += 1
                stats[player_one]["total_score"] += 3
            elif player_one_score < player_two_score:
                stats[player_two]["wins"] += 1
                stats[player_one]["losses"] += 1
                stats[player_two]["total_score"] += 3
            else:
                stats[player_one]["total_score"] += 1
                stats[player_two]["total_score"] += 1

    return stats


def format_season_table(manager_info, stats):
    print(
        f"{'Name':<20} {'Team':<25} {'Wins':<5} {'Losses':<7} {'Total Pts':<10} {'Total Score':<10}"
    )
    print("-" * 75)

    for manager_id in manager_info:
        name = manager_info[manager_id]["name"]
        team = manager_info[manager_id]["team_name"]
        wins = stats[manager_id]["wins"]
        losses = stats[manager_id]["losses"]
        total_pts = stats[manager_id]["total_points"]
        total_score = stats[manager_id]["total_score"]

        print(
            f"{name:<20} {team:<25} {wins:<5} {losses:<7} {total_pts:<10} {total_score:<10}"
        )


def is_substitute(manager_id, player_id, gameweek_subs):
    team_subs = gameweek_subs.get(manager_id)["gameWeekSubs"]
    return "True" if player_id in team_subs else "False"


current_gameweek = get_gameweek()
bootstrap_data = get_bootstrap_data()
league_data = get_league()
manager_info = get_manager_info(league_data)

this_week = get_current_gameweek_standings(
    league_data=league_data, gameweek=current_gameweek, manager_info=manager_info
)
statistics = get_full_season_standings(
    league_data=league_data, manager_info=manager_info
)

teams = get_teams(manager_info=manager_info, gameweek=current_gameweek)
gameweek_data = get_gameweek_data(gameweek=current_gameweek)
players = get_player_info(teams_data=teams, gameweek_data=gameweek_data)
subs, just_gameweek_players = get_player_info(
    teams_data=teams, gameweek_data=gameweek_data
)
names = get_player_names(
    player_info=just_gameweek_players, bootstrap_data=bootstrap_data
)

for player_id, info in names.items():
    for manager_id, team_data in teams.items():
        if player_id in [str(pick["element"]) for pick in team_data["picks"]]:
            info["manager"] = manager_info[manager_id]["name"]
            info["manager_id"] = manager_id
            info["team_name"] = manager_info[manager_id]["team_name"]
            break

print(f"League Name: {league_data['league']['name']}, Gameweek: {current_gameweek}")
print("\n***Current Gameweek Standings:***")
print(f"{'Manager':<25} {'Points':<7} {'Score':<6} {'Home':<5}")
print("-" * 50)
for manager_id, data in this_week.items():
    name = manager_info[manager_id]["name"]
    points = data["points"]
    score = data["score"]
    home = "Yes" if data["home"] else "No"
    print(f"{name:<25} {points:<7} {score:<6} {home:<5}")

print("\n***Game outcomes this week:*** \n")
for manager_id, info in this_week.items():
    if info["outcome"] == "won":
        print(f"{manager_info[manager_id]['name']} defeated {info['opponent']}")
    elif info["outcome"] == "draw":
        print(f"{manager_info[manager_id]['name']} drew against {info['opponent']}")
# players, goals this gameweek
print("\n *** Players, goals, & teams for the current gameweek:***")
print(
    "{'Player':<45} {'Goals':<10} {'Points':<10} {'Manager':<20} {'Team':<30} {'Position':<20} {'Ended Gameweek on Bench':<20}"
)
print("-" * 165)
for player_id, info in names.items():
    print(
        f"{info['name']:<45} {info ['goals']:<10} {info['points']:<10} {info['manager']:<20} {info['team_name']:<30} {info['position']:<20} {is_substitute(info['manager_id'], player_id, subs):<20}"
    )

print("\n*** Substitutions made this week:***")
for manager in subs:
    print(f"- {manager_info[manager]["name"]}:")
    if len(subs[manager]["subsMade"]) == 0:
        print("None")
    for sub in subs[manager]["subsMade"]:
        print(
            f"in: {names[str(sub["element_in"])]['name']}, out: {names[str(sub["element_out"])]['name']}"
        )


print("\n***Full season standings:***\n")
format_season_table(manager_info, statistics)
